# G'AYRAT SCHOOL — O'quv Markaz Boshqaruv Tizimi (Backend + Telegram Bot)

To'liq ishlaydigan **Python** backend (FastAPI) va **Telegram bot** (aiogram 3.x),
G'AYRAT SCHOOL o'quv markazi uchun. Talabnomadagi barcha asosiy funksiyalar
(login/OTP, o'quvchi kabineti, kurslar, dars jadvali, davomat, natijalar,
yangiliklar, bildirishnomalar, admin va o'qituvchi panellari, rollar) real
kod bilan ishlangan.

> **Eslatma:** talabnomada frontend uchun React + TypeScript so'ralgan edi,
> lekin ushbu so'rovda faqat **Python kod** talab qilingani sababli, bu yerda
> to'liq **backend API + Telegram bot** taqdim etilgan. API Swagger orqali
> to'liq hujjatlashtirilgan (`/docs`) va istalgan frontend (React, Vue va h.k.)
> shu API'ga ulanishi mumkin.

## 1. Tuzilma

```
gayrat_school/
├── app/                      # FastAPI backend
│   ├── main.py                # Ilova kirish nuqtasi
│   ├── config.py               # .env sozlamalari
│   ├── database.py             # SQLAlchemy engine/session
│   ├── models.py                # Barcha DB modellari
│   ├── schemas.py               # Pydantic request/response sxemalari
│   ├── security.py              # JWT, parol hash, OTP, rol tekshirish
│   ├── seed.py                   # Demo ma'lumotlar
│   └── routers/
│       ├── auth.py               # Login, OTP, parolni tiklash
│       ├── students.py            # O'quvchi kabineti + admin CRUD
│       ├── courses.py              # Kurslar va guruhlar
│       ├── schedule.py              # Dars jadvali
│       ├── attendance.py             # Davomat
│       ├── results.py                 # Natijalar
│       ├── news.py                     # Yangiliklar (+ bildirishnoma yaratish)
│       ├── notifications.py             # Bildirishnomalar ro'yxati
│       ├── teacher.py                    # O'qituvchi paneli
│       └── admin.py                       # Admin dashboard statistikasi
├── bot/                       # Telegram bot
│   ├── bot.py                   # Asosiy bot (menyular, login, barcha bo'limlar)
│   └── notify_worker.py          # Bazadagi bildirishnomalarni Telegramga yuboruvchi worker
├── requirements.txt
├── .env.example
└── README.md
```

## 2. O'rnatish

```bash
cd gayrat_school
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env
# .env faylini oching va quyidagilarni to'ldiring:
#   JWT_SECRET_KEY   — tasodifiy uzun maxfiy kalit
#   TELEGRAM_BOT_TOKEN — @BotFather'dan olingan token
#   DATABASE_URL       — kerak bo'lsa PostgreSQL manziliga o'zgartiring
```

## 3. Bazani tayyorlash va demo ma'lumotlar

```bash
python -m app.seed
```

Bu quyidagi demo hisoblarni yaratadi:

| Rol       | Login     | Parol         |
|-----------|-----------|---------------|
| Super admin | `admin`    | `Admin123!`   |
| O'qituvchi  | `teacher1` | `Teacher123!` |
| O'quvchi    | `student1` | `Student123!` |

## 4. Backend'ni ishga tushirish

```bash
uvicorn app.main:app --reload
```

- API: http://localhost:8000
- Swagger hujjatlar: **http://localhost:8000/docs**
- ReDoc: http://localhost:8000/redoc

## 5. Telegram botni ishga tushirish

```bash
python -m bot.bot
```

Botga `/start` yuboring → 🔐 Kirish tugmasi orqali login/parol bilan kiring →
barcha menyular (Profilim, Kurslarim, Dars jadvali, Yangiliklar, Natijalarim,
Davomat, O'qituvchim, Bog'lanish) ishlaydi.

Login muvaffaqiyatli bo'lganda, botning Telegram `chat_id`si avtomatik ravishda
foydalanuvchi profiliga bog'lanadi — shu orqali unga push-bildirishnomalar
(yangi yangilik, yangi baho va h.k.) yuborish mumkin bo'ladi.

### Bildirishnoma workeri (ixtiyoriy)

Admin yangi yangilik e'lon qilganda, tizim ichki `notifications` yozuvini
yaratadi. Buni haqiqiy Telegram xabariga aylantirish uchun worker'ni
ishga tushiring:

```bash
python -m bot.notify_worker --loop
```

Yoki cron orqali har daqiqada bir marta:
```
* * * * * cd /path/to/gayrat_school && python -m bot.notify_worker
```

## 6. Asosiy API endpointlari

| Bo'lim | Endpoint | Tavsif |
|---|---|---|
| Auth | `POST /api/auth/login` | Login + parol bilan kirish |
| Auth | `POST /api/auth/forgot-password` | OTP kod yuborish |
| Auth | `POST /api/auth/verify-otp` | Kodni tasdiqlash |
| Auth | `POST /api/auth/reset-password` | Yangi parol o'rnatish |
| O'quvchi | `GET /api/students/me/dashboard` | Shaxsiy kabinet ma'lumotlari |
| O'quvchi | `GET/POST/PUT/DELETE /api/students` | Admin uchun CRUD |
| Kurslar | `GET/POST/PUT/DELETE /api/courses` | Kurslarni boshqarish |
| Guruhlar | `GET/POST/PUT/DELETE /api/groups` | Guruhlarni boshqarish |
| Jadval | `GET /api/schedule/me` | O'quvchining dars jadvali |
| Davomat | `POST /api/attendance/mark` | O'qituvchi/admin davomat belgilaydi |
| Natijalar | `GET /api/results/me`, `POST /api/results` | Baholar va testlar |
| Yangiliklar | `GET/POST/PUT/DELETE /api/news` | Yangiliklarni boshqarish |
| O'qituvchi | `GET /api/teacher/me/groups`, `/me/students` | O'qituvchi paneli |
| Admin | `GET /api/admin/dashboard` | Umumiy statistika |

Barcha himoyalangan endpointlar `Authorization: Bearer <access_token>` header
talab qiladi.

## 7. Xavfsizlik

- Parollar **bcrypt** bilan xeshlanadi (oddiy matn hech qachon saqlanmaydi).
- Autentifikatsiya **JWT** (access + refresh token) orqali.
- Rolga asoslangan ruxsatlar (`super_admin`, `admin`, `teacher`, `student`)
  har bir endpoint uchun `require_roles()` dependency orqali tekshiriladi.
- Login urinishlari soddagina rate-limit qilingan (15 daqiqada 5 marta xato —
  production'da Redis asosidagi yechim tavsiya etiladi).
- CORS sozlamalari production'da aniq domenlar bilan cheklanishi kerak.

## 8. Keyingi qadamlar (production uchun tavsiyalar)

- SQLite o'rniga **PostgreSQL** ishlating (`DATABASE_URL` orqali) va
  **Alembic** bilan migratsiyalarni boshqaring.
- Fayllarni (profil rasmlari, yangilik rasmlari) saqlash uchun S3/Cloud
  Storage ulang (`photo_url`/`image_url` maydonlari tayyor).
- `notify_worker.py`ni systemd/Supervisor orqali doimiy xizmat sifatida
  ishga tushiring.
- Frontend (React + TypeScript + Tailwind) shu API'ga ulanib, talabnomadagi
  22 sahifani (login, dashboard, profil, kurslar, jadval, davomat, natijalar,
  yangiliklar, admin panel va h.k.) qura oladi — barcha kerakli ma'lumotlar
  API orqali allaqachon taqdim etilgan.
