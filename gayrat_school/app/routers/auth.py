import datetime as dt

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.config import settings
from app.models import User, OTPCode
from app.schemas import (
    LoginRequest, TokenResponse, ForgotPasswordRequest,
    VerifyOTPRequest, ResetPasswordRequest,
)
from app.security import (
    verify_password, hash_password, create_access_token,
    create_refresh_token, decode_token, generate_otp_code, get_current_user,
)

router = APIRouter(prefix="/api/auth", tags=["Autentifikatsiya"])

# Login urinishlarini soddagina xotirada cheklash (production'da Redis tavsiya etiladi)
_failed_attempts: dict[str, list[dt.datetime]] = {}
MAX_ATTEMPTS = 5
WINDOW_MINUTES = 15


def _check_rate_limit(login: str):
    now = dt.datetime.utcnow()
    attempts = [t for t in _failed_attempts.get(login, []) if (now - t).total_seconds() < WINDOW_MINUTES * 60]
    _failed_attempts[login] = attempts
    if len(attempts) >= MAX_ATTEMPTS:
        raise HTTPException(status_code=429, detail="Ko'p marta noto'g'ri urinish. Birozdan so'ng qayta urining.")


def _register_failed_attempt(login: str):
    _failed_attempts.setdefault(login, []).append(dt.datetime.utcnow())


@router.post("/login", response_model=TokenResponse)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    """Login + parol orqali kirish. Login = username yoki telefon raqami bo'lishi mumkin."""
    _check_rate_limit(data.login)

    user = (
        db.query(User)
        .filter((User.login == data.login) | (User.phone == data.login))
        .first()
    )
    if not user or not verify_password(data.password, user.hashed_password):
        _register_failed_attempt(data.login)
        raise HTTPException(status_code=401, detail="Login yoki parol noto'g'ri")

    if not user.is_active:
        raise HTTPException(status_code=403, detail="Hisobingiz bloklangan. Administratorga murojaat qiling.")

    access = create_access_token(user.id, user.role.value)
    refresh = create_refresh_token(user.id)
    return TokenResponse(access_token=access, refresh_token=refresh, role=user.role)


@router.post("/refresh", response_model=TokenResponse)
def refresh_token(refresh_token: str, db: Session = Depends(get_db)):
    payload = decode_token(refresh_token)
    if payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Noto'g'ri refresh token")
    user = db.query(User).filter(User.id == int(payload["sub"])).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="Foydalanuvchi topilmadi")
    access = create_access_token(user.id, user.role.value)
    new_refresh = create_refresh_token(user.id)
    return TokenResponse(access_token=access, refresh_token=new_refresh, role=user.role)


@router.post("/link-telegram")
def link_telegram(chat_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Foydalanuvchining Telegram chat_id'sini profiliga bog'laydi (bot orqali chaqiriladi),
    shu orqali unga push-bildirishnomalar yuborish mumkin bo'ladi."""
    user.telegram_chat_id = chat_id
    db.commit()
    return {"message": "Telegram akkaunt bog'landi"}


@router.post("/forgot-password")
def forgot_password(data: ForgotPasswordRequest, db: Session = Depends(get_db)):
    """Telefon raqam orqali OTP kod yuboradi (bu yerda demo uchun kod javobda qaytariladi;
    productionda bu SMS/Telegram orqali yuboriladi va javobda ko'rsatilmaydi)."""
    user = db.query(User).filter(User.phone == data.phone).first()
    if not user:
        # Xavfsizlik uchun mavjud/mavjud emasligini oshkor qilmaymiz
        return {"message": "Agar raqam ro'yxatdan o'tgan bo'lsa, tasdiqlash kodi yuborildi."}

    code = generate_otp_code()
    otp = OTPCode(
        user_id=user.id,
        code=code,
        purpose="password_reset",
        expires_at=dt.datetime.utcnow() + dt.timedelta(minutes=settings.OTP_EXPIRE_MINUTES),
    )
    db.add(otp)
    db.commit()

    # TODO: productionda kodni SMS yoki Telegram bot orqali yuboring (send_telegram_otp)
    return {"message": "Tasdiqlash kodi yuborildi.", "demo_code": code}


@router.post("/verify-otp")
def verify_otp(data: VerifyOTPRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.phone == data.phone).first()
    if not user:
        raise HTTPException(status_code=404, detail="Foydalanuvchi topilmadi")

    otp = (
        db.query(OTPCode)
        .filter(OTPCode.user_id == user.id, OTPCode.code == data.code, OTPCode.is_used == False)  # noqa: E712
        .order_by(OTPCode.id.desc())
        .first()
    )
    if not otp or otp.expires_at < dt.datetime.utcnow():
        raise HTTPException(status_code=400, detail="Kod noto'g'ri yoki muddati tugagan")

    return {"message": "Kod tasdiqlandi", "valid": True}


@router.post("/reset-password")
def reset_password(data: ResetPasswordRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.phone == data.phone).first()
    if not user:
        raise HTTPException(status_code=404, detail="Foydalanuvchi topilmadi")

    otp = (
        db.query(OTPCode)
        .filter(OTPCode.user_id == user.id, OTPCode.code == data.code, OTPCode.is_used == False)  # noqa: E712
        .order_by(OTPCode.id.desc())
        .first()
    )
    if not otp or otp.expires_at < dt.datetime.utcnow():
        raise HTTPException(status_code=400, detail="Kod noto'g'ri yoki muddati tugagan")

    user.hashed_password = hash_password(data.new_password)
    otp.is_used = True
    db.commit()
    return {"message": "Parol muvaffaqiyatli yangilandi"}
