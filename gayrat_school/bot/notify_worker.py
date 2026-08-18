"""
Bildirishnoma yuboruvchi worker.

Bazadagi `notifications` jadvalida yaratilgan, lekin hali Telegramga
yuborilmagan (is_sent_to_telegram=False) yozuvlarni topib, tegishli
foydalanuvchining telegram_chat_id'siga xabar yuboradi.

Bu skriptni cron orqali har 1 daqiqada ishga tushirish tavsiya etiladi:
    * * * * * cd /path/to/gayrat_school && python -m bot.notify_worker

Yoki uzluksiz rejimda:
    python -m bot.notify_worker --loop
"""
import asyncio
import sys
import time

from aiogram import Bot

from app.config import settings
from app.database import SessionLocal
from app.models import Notification, User


async def send_pending_notifications():
    if not settings.TELEGRAM_BOT_TOKEN:
        print("TELEGRAM_BOT_TOKEN sozlanmagan, worker o'tkazib yuborildi.")
        return

    bot = Bot(token=settings.TELEGRAM_BOT_TOKEN)
    db = SessionLocal()
    try:
        pending = (
            db.query(Notification)
            .filter(Notification.is_sent_to_telegram == False)  # noqa: E712
            .limit(200)
            .all()
        )
        for notif in pending:
            user = db.query(User).filter(User.id == notif.user_id).first()
            if not user or not user.telegram_chat_id:
                notif.is_sent_to_telegram = True  # chat_id yo'q — qayta urinmaslik uchun belgilaymiz
                continue
            text = f"{notif.title}\n\n{notif.body or ''}"
            try:
                await bot.send_message(chat_id=int(user.telegram_chat_id), text=text)
                notif.is_sent_to_telegram = True
            except Exception as exc:  # noqa: BLE001
                print(f"Xabar yuborishda xatolik (user_id={user.id}): {exc}")
        db.commit()
    finally:
        db.close()
        await bot.session.close()


def main():
    loop_mode = "--loop" in sys.argv
    if not loop_mode:
        asyncio.run(send_pending_notifications())
        return

    print("Notification worker uzluksiz rejimda ishga tushdi (har 30 soniyada tekshiradi)...")
    while True:
        asyncio.run(send_pending_notifications())
        time.sleep(30)


if __name__ == "__main__":
    main()
