import datetime as dt
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import News, User, RoleEnum, NewsStatusEnum, Notification, NotificationTypeEnum
from app.schemas import NewsCreate, NewsOut
from app.security import require_roles, get_current_user

router = APIRouter(prefix="/api/news", tags=["Yangiliklar"])


@router.get("", response_model=List[NewsOut])
def list_news(db: Session = Depends(get_db)):
    """Hamma ko'ra oladigan e'lon qilingan yangiliklar ro'yxati (login talab qilinmaydi)."""
    return (
        db.query(News)
        .filter(News.status == NewsStatusEnum.published)
        .order_by(News.published_at.desc())
        .all()
    )


@router.get("/{news_id}", response_model=NewsOut)
def get_news(news_id: int, db: Session = Depends(get_db)):
    news = db.query(News).filter(News.id == news_id).first()
    if not news:
        raise HTTPException(status_code=404, detail="Yangilik topilmadi")
    return news


@router.post("", response_model=NewsOut, status_code=201)
def create_news(
    data: NewsCreate,
    current_user: User = Depends(require_roles(RoleEnum.admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    news = News(**data.model_dump(), created_by_id=current_user.id)
    if news.status == NewsStatusEnum.published:
        news.published_at = dt.datetime.utcnow()
    db.add(news)
    db.commit()
    db.refresh(news)

    if news.status == NewsStatusEnum.published:
        _notify_students_about_news(db, news)

    return news


@router.put("/{news_id}", response_model=NewsOut)
def update_news(
    news_id: int,
    data: NewsCreate,
    current_user: User = Depends(require_roles(RoleEnum.admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    news = db.query(News).filter(News.id == news_id).first()
    if not news:
        raise HTTPException(status_code=404, detail="Yangilik topilmadi")

    was_draft = news.status != NewsStatusEnum.published
    for field, value in data.model_dump().items():
        setattr(news, field, value)
    if was_draft and news.status == NewsStatusEnum.published:
        news.published_at = dt.datetime.utcnow()
        _notify_students_about_news(db, news)

    db.commit()
    db.refresh(news)
    return news


@router.delete("/{news_id}", status_code=204)
def delete_news(
    news_id: int,
    current_user: User = Depends(require_roles(RoleEnum.admin, RoleEnum.super_admin)),
    db: Session = Depends(get_db),
):
    news = db.query(News).filter(News.id == news_id).first()
    if not news:
        raise HTTPException(status_code=404, detail="Yangilik topilmadi")
    db.delete(news)
    db.commit()
    return None


def _notify_students_about_news(db: Session, news: News):
    """Yangilik e'lon qilinganda barcha (yoki tegishli auditoriya) foydalanuvchilarga
    ichki bildirishnoma yozuvi yaratadi. Haqiqiy Telegram push xabari
    bot/bot.py dagi notification worker orqali yuboriladi."""
    query = db.query(User).filter(User.is_active == True)  # noqa: E712
    if news.audience == "students":
        query = query.filter(User.role == RoleEnum.student)
    elif news.audience == "teachers":
        query = query.filter(User.role == RoleEnum.teacher)

    for user in query.all():
        db.add(Notification(
            user_id=user.id,
            type=NotificationTypeEnum.news,
            title=f"🔔 Yangi yangilik: {news.title}",
            body=news.short_text or news.title,
        ))
    db.commit()
