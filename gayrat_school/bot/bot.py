"""
G'AYRAT SCHOOL — Telegram Bot (aiogram 3.x)

Ishga tushirish:
    python -m bot.bot

Bot backend API bilan HTTP orqali gaplashadi (BACKEND_BASE_URL, .env faylida).
Har bir foydalanuvchining JWT tokeni RAM'da chat_id bo'yicha saqlanadi (soddalik uchun;
production'da buni Redis yoki DB'da saqlash tavsiya etiladi).
"""
import asyncio
import logging
import datetime as dt

import httpx
from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    Message, CallbackQuery, ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardRemove,
)

from app.config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("gayrat_school_bot")

API_BASE = settings.BACKEND_BASE_URL.rstrip("/")

# chat_id -> {"access_token": str, "refresh_token": str, "role": str}
SESSIONS: dict[int, dict] = {}

router = Router()


# ---------------------------------------------------------------------------
# Klaviaturalar
# ---------------------------------------------------------------------------
def main_menu_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🔐 Kirish"), KeyboardButton(text="👤 Profilim")],
            [KeyboardButton(text="📚 Kurslarim"), KeyboardButton(text="📅 Dars jadvali")],
            [KeyboardButton(text="📰 Yangiliklar"), KeyboardButton(text="📊 Natijalarim")],
            [KeyboardButton(text="🕐 Davomat"), KeyboardButton(text="👨‍🏫 O'qituvchim")],
            [KeyboardButton(text="📞 Bog'lanish")],
        ],
        resize_keyboard=True,
    )


def login_needed_text() -> str:
    return "Bu bo'limdan foydalanish uchun avval 🔐 Kirish orqali tizimga kiring."


# ---------------------------------------------------------------------------
# FSM holatlari (login jarayoni)
# ---------------------------------------------------------------------------
class LoginStates(StatesGroup):
    waiting_login = State()
    waiting_password = State()


class ForgotPasswordStates(StatesGroup):
    waiting_phone = State()
    waiting_otp = State()
    waiting_new_password = State()


# ---------------------------------------------------------------------------
# Yordamchi funksiyalar — Backend API bilan ishlash
# ---------------------------------------------------------------------------
async def api_post(path: str, json: dict, token: str | None = None):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.post(f"{API_BASE}{path}", json=json, headers=headers)
        return resp


async def api_get(path: str, token: str | None = None):
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(f"{API_BASE}{path}", headers=headers)
        return resp


def get_token(chat_id: int) -> str | None:
    session = SESSIONS.get(chat_id)
    return session["access_token"] if session else None


def require_login(chat_id: int) -> bool:
    return chat_id in SESSIONS


# ---------------------------------------------------------------------------
# /start
# ---------------------------------------------------------------------------
@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    text = (
        "🎓 <b>G'AYRAT SCHOOL</b>\n"
        "<i>\"Ta'lim — kelajak sari eng kuchli qadam!\"</i>\n\n"
        "Quyidagi menyudan kerakli bo'limni tanlang:"
    )
    await message.answer(text, reply_markup=main_menu_kb(), parse_mode="HTML")


# ---------------------------------------------------------------------------
# Kirish (login) oqimi
# ---------------------------------------------------------------------------
@router.message(F.text == "🔐 Kirish")
async def start_login(message: Message, state: FSMContext):
    if require_login(message.chat.id):
        await message.answer("Siz allaqachon tizimga kirgansiz. Chiqish uchun /logout buyrug'ini yuboring.")
        return
    await state.set_state(LoginStates.waiting_login)
    await message.answer(
        "Login yoki telefon raqamingizni kiriting:\n"
        "(Parolni unutgan bo'lsangiz — /forgot buyrug'ini yuboring)",
        reply_markup=ReplyKeyboardRemove(),
    )


@router.message(LoginStates.waiting_login)
async def process_login_input(message: Message, state: FSMContext):
    await state.update_data(login=message.text.strip())
    await state.set_state(LoginStates.waiting_password)
    await message.answer("Parolingizni kiriting:")


@router.message(LoginStates.waiting_password)
async def process_password_input(message: Message, state: FSMContext):
    data = await state.get_data()
    login_value = data.get("login")
    password = message.text.strip()

    # Xavfsizlik uchun parolni chatdan darhol o'chiramiz (agar mumkin bo'lsa)
    try:
        await message.delete()
    except Exception:
        pass

    resp = await api_post("/api/auth/login", {"login": login_value, "password": password})

    if resp.status_code != 200:
        detail = resp.json().get("detail", "Login yoki parol noto'g'ri") if resp.headers.get(
            "content-type", ""
        ).startswith("application/json") else "Xatolik yuz berdi"
        await message.answer(f"❌ {detail}\n\nQaytadan urinish uchun 🔐 Kirish tugmasini bosing.",
                              reply_markup=main_menu_kb())
        await state.clear()
        return

    payload = resp.json()
    SESSIONS[message.chat.id] = {
        "access_token": payload["access_token"],
        "refresh_token": payload["refresh_token"],
        "role": payload["role"],
    }
    await state.clear()

    # Telegram chat_id ni profilga bog'laymiz — shu orqali push-bildirishnomalar yuboriladi
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            await client.post(
                f"{API_BASE}/api/auth/link-telegram",
                params={"chat_id": str(message.chat.id)},
                headers={"Authorization": f"Bearer {payload['access_token']}"},
            )
    except Exception as exc:  # noqa: BLE001
        logger.warning("Telegram chat_id bog'lashda xatolik: %s", exc)

    await message.answer(
        "✅ Muvaffaqiyatli kirdingiz! Xush kelibsiz, G'AYRAT SCHOOL platformasiga.",
        reply_markup=main_menu_kb(),
    )


@router.message(F.text == "/logout")
async def logout(message: Message):
    SESSIONS.pop(message.chat.id, None)
    await message.answer("Tizimdan chiqdingiz. Qayta kirish uchun 🔐 Kirish tugmasini bosing.",
                          reply_markup=main_menu_kb())


# ---------------------------------------------------------------------------
# Parolni tiklash (OTP)
# ---------------------------------------------------------------------------
@router.message(F.text == "/forgot")
async def forgot_password_start(message: Message, state: FSMContext):
    await state.set_state(ForgotPasswordStates.waiting_phone)
    await message.answer("Ro'yxatdan o'tgan telefon raqamingizni kiriting (masalan: +998901234567):",
                          reply_markup=ReplyKeyboardRemove())


@router.message(ForgotPasswordStates.waiting_phone)
async def forgot_password_phone(message: Message, state: FSMContext):
    phone = message.text.strip()
    resp = await api_post("/api/auth/forgot-password", {"phone": phone})
    await state.update_data(phone=phone)
    if resp.status_code == 200:
        await state.set_state(ForgotPasswordStates.waiting_otp)
        await message.answer("📩 Agar raqam tizimda mavjud bo'lsa, tasdiqlash kodi yuborildi.\n"
                              "Kodni kiriting:")
    else:
        await message.answer("Xatolik yuz berdi. Qaytadan urinib ko'ring.", reply_markup=main_menu_kb())
        await state.clear()


@router.message(ForgotPasswordStates.waiting_otp)
async def forgot_password_otp(message: Message, state: FSMContext):
    await state.update_data(code=message.text.strip())
    await state.set_state(ForgotPasswordStates.waiting_new_password)
    await message.answer("Yangi parolni kiriting:")


@router.message(ForgotPasswordStates.waiting_new_password)
async def forgot_password_new_password(message: Message, state: FSMContext):
    data = await state.get_data()
    new_password = message.text.strip()
    try:
        await message.delete()
    except Exception:
        pass

    resp = await api_post("/api/auth/reset-password", {
        "phone": data["phone"], "code": data["code"], "new_password": new_password,
    })
    await state.clear()
    if resp.status_code == 200:
        await message.answer("✅ Parolingiz muvaffaqiyatli yangilandi. Endi tizimga kiring.",
                              reply_markup=main_menu_kb())
    else:
        detail = resp.json().get("detail", "Xatolik")
        await message.answer(f"❌ {detail}", reply_markup=main_menu_kb())


# ---------------------------------------------------------------------------
# Profilim
# ---------------------------------------------------------------------------
@router.message(F.text == "👤 Profilim")
async def my_profile(message: Message):
    token = get_token(message.chat.id)
    if not token:
        await message.answer(login_needed_text())
        return

    resp = await api_get("/api/students/me/dashboard", token=token)
    if resp.status_code != 200:
        await message.answer("Profil ma'lumotlarini olishda xatolik yuz berdi.")
        return

    d = resp.json()
    text = (
        f"👤 <b>{d['full_name']}</b>\n\n"
        f"📚 Guruh: {d.get('group_name') or '—'}\n"
        f"🎯 Kurs: {d.get('course_name') or '—'}\n"
        f"👨‍🏫 O'qituvchi: {d.get('teacher_name') or '—'}\n\n"
        f"📅 Davomat: <b>{d['attendance_percent']}%</b>\n"
        f"⭐ O'rtacha baho: <b>{d['average_score']}</b>\n"
        f"📝 Bajarilmagan topshiriqlar: <b>{d['pending_homeworks']}</b>\n"
        f"⏰ Keyingi dars: {d.get('next_lesson') or '—'}"
    )
    await message.answer(text, parse_mode="HTML")


# ---------------------------------------------------------------------------
# Kurslarim
# ---------------------------------------------------------------------------
@router.message(F.text == "📚 Kurslarim")
async def my_courses(message: Message):
    token = get_token(message.chat.id)
    if not token:
        await message.answer(login_needed_text())
        return

    resp = await api_get("/api/students/me/dashboard", token=token)
    if resp.status_code != 200:
        await message.answer("Ma'lumot topilmadi.")
        return
    d = resp.json()
    if not d.get("course_name"):
        await message.answer("Siz hozircha hech qanday kursga biriktirilmagansiz.")
        return
    text = (
        f"📚 <b>{d['course_name']}</b>\n"
        f"👥 Guruh: {d.get('group_name')}\n"
        f"👨‍🏫 O'qituvchi: {d.get('teacher_name')}"
    )
    await message.answer(text, parse_mode="HTML")


# ---------------------------------------------------------------------------
# Dars jadvali
# ---------------------------------------------------------------------------
@router.message(F.text == "📅 Dars jadvali")
async def my_schedule(message: Message):
    token = get_token(message.chat.id)
    if not token:
        await message.answer(login_needed_text())
        return

    resp = await api_get("/api/schedule/me", token=token)
    if resp.status_code != 200 or not resp.json():
        await message.answer("Dars jadvali topilmadi.")
        return

    lessons = resp.json()
    lines = ["📅 <b>Dars jadvalingiz:</b>\n"]
    for lesson in lessons:
        lines.append(
            f"• {lesson['weekday']} — {lesson['start_time']}–{lesson['end_time']}"
            f" ({lesson.get('room') or 'xona ko\u2019rsatilmagan'})"
        )
    await message.answer("\n".join(lines), parse_mode="HTML")


# ---------------------------------------------------------------------------
# Yangiliklar
# ---------------------------------------------------------------------------
@router.message(F.text == "📰 Yangiliklar")
async def news_list(message: Message):
    resp = await api_get("/api/news")
    if resp.status_code != 200 or not resp.json():
        await message.answer("Hozircha yangiliklar mavjud emas.")
        return

    news_items = resp.json()[:5]
    for item in news_items:
        kb = InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text="Batafsil", callback_data=f"news:{item['id']}")
        ]])
        date_str = item.get("published_at", "")[:10]
        text = f"📰 <b>{item['title']}</b>\n🗓 {date_str}\n\n{item.get('short_text') or ''}"
        await message.answer(text, parse_mode="HTML", reply_markup=kb)


@router.callback_query(F.data.startswith("news:"))
async def news_detail(callback: CallbackQuery):
    news_id = callback.data.split(":")[1]
    resp = await api_get(f"/api/news/{news_id}")
    if resp.status_code != 200:
        await callback.answer("Yangilik topilmadi", show_alert=True)
        return
    item = resp.json()
    await callback.message.answer(f"📰 <b>{item['title']}</b>\n\n{item['full_text']}", parse_mode="HTML")
    await callback.answer()


# ---------------------------------------------------------------------------
# Natijalarim
# ---------------------------------------------------------------------------
@router.message(F.text == "📊 Natijalarim")
async def my_results(message: Message):
    token = get_token(message.chat.id)
    if not token:
        await message.answer(login_needed_text())
        return

    resp = await api_get("/api/results/me", token=token)
    if resp.status_code != 200 or not resp.json():
        await message.answer("Hozircha natijalar mavjud emas.")
        return

    results = resp.json()
    type_emoji = {"test": "📝", "homework": "📚", "exam": "🎓"}
    lines = ["📊 <b>Natijalaringiz:</b>\n"]
    for r in results[:10]:
        emoji = type_emoji.get(r["type"], "•")
        lines.append(f"{emoji} {r['title']} — <b>{r['score']}/{r['max_score']}</b> ({r['date']})")
    await message.answer("\n".join(lines), parse_mode="HTML")


# ---------------------------------------------------------------------------
# Davomat
# ---------------------------------------------------------------------------
@router.message(F.text == "🕐 Davomat")
async def my_attendance(message: Message):
    token = get_token(message.chat.id)
    if not token:
        await message.answer(login_needed_text())
        return

    resp = await api_get("/api/attendance/me", token=token)
    if resp.status_code != 200 or not resp.json():
        await message.answer("Davomat ma'lumotlari mavjud emas.")
        return

    records = resp.json()
    present = sum(1 for r in records if r["status"] == "present")
    total = len(records)
    percent = round(present / total * 100, 1) if total else 0

    lines = [f"🕐 <b>Davomat: {percent}%</b>\n"]
    status_emoji = {"present": "✅", "absent": "❌", "late": "⏰", "excused": "📄"}
    for r in records[:10]:
        emoji = status_emoji.get(r["status"], "•")
        status_text = {"present": "Kelgan", "absent": "Kelmagan", "late": "Kechikkan", "excused": "Sababli"}
        lines.append(f"{emoji} {r['date']} — {status_text.get(r['status'], r['status'])}")
    await message.answer("\n".join(lines), parse_mode="HTML")


# ---------------------------------------------------------------------------
# O'qituvchim
# ---------------------------------------------------------------------------
@router.message(F.text == "👨‍🏫 O'qituvchim")
async def my_teacher(message: Message):
    token = get_token(message.chat.id)
    if not token:
        await message.answer(login_needed_text())
        return

    resp = await api_get("/api/students/me/dashboard", token=token)
    if resp.status_code != 200 or not resp.json().get("teacher_name"):
        await message.answer("O'qituvchi ma'lumoti topilmadi.")
        return

    d = resp.json()
    await message.answer(f"👨‍🏫 <b>{d['teacher_name']}</b>\nKursingiz: {d.get('course_name')}",
                          parse_mode="HTML")


# ---------------------------------------------------------------------------
# Bog'lanish
# ---------------------------------------------------------------------------
@router.message(F.text == "📞 Bog'lanish")
async def contact(message: Message):
    text = (
        "📞 <b>G'AYRAT SCHOOL bilan bog'lanish</b>\n\n"
        "☎️ Telefon: +998 90 123-45-67\n"
        "📍 Manzil: Toshkent shahri\n"
        "🌐 Veb-sayt: gayratschool.uz (namuna)\n"
        "📧 Email: info@gayratschool.uz"
    )
    await message.answer(text, parse_mode="HTML")


# ---------------------------------------------------------------------------
# Noma'lum xabarlar uchun
# ---------------------------------------------------------------------------
@router.message(StateFilter(None))
async def fallback(message: Message):
    await message.answer(
        "Kechirasiz, buni tushunmadim. Iltimos, menyudagi tugmalardan birini tanlang.",
        reply_markup=main_menu_kb(),
    )


# ---------------------------------------------------------------------------
# Ishga tushirish
# ---------------------------------------------------------------------------
async def main():
    if not settings.TELEGRAM_BOT_TOKEN:
        raise RuntimeError(
            "TELEGRAM_BOT_TOKEN sozlanmagan. .env fayliga haqiqiy bot tokenini kiriting."
        )
    bot = Bot(token=settings.TELEGRAM_BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)
    logger.info("G'AYRAT SCHOOL bot ishga tushdi...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
