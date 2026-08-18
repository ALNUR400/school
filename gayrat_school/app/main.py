"""
G'AYRAT SCHOOL — O'quv Markaz Boshqaruv Tizimi
Asosiy FastAPI ilovasi. Barcha routerlar shu yerda ulanadi.

Ishga tushirish:
    uvicorn app.main:app --reload

Swagger hujjatlar: http://localhost:8000/docs
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, engine
from app.routers import (
    auth, students, courses, schedule, attendance,
    results, news, notifications, teacher, admin,
)

# Jadvallarni avtomatik yaratish (production'da Alembic migratsiyalari tavsiya etiladi)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="G'AYRAT SCHOOL API",
    description="O'quv markazi uchun to'liq boshqaruv tizimi backend API'si "
                "(o'quvchi, o'qituvchi, admin va Telegram bot uchun).",
    version="1.0.0",
)

# CORS — React frontend bilan ishlash uchun (production'da domenlarni cheklang)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(students.router)
app.include_router(courses.router)
app.include_router(courses.groups_router)
app.include_router(schedule.router)
app.include_router(attendance.router)
app.include_router(results.router)
app.include_router(news.router)
app.include_router(notifications.router)
app.include_router(teacher.router)
app.include_router(admin.router)


@app.get("/", tags=["Health"])
def root():
    return {
        "platform": "G'AYRAT SCHOOL",
        "status": "ishlayapti",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok"}
