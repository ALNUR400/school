"""
G'AYRAT SCHOOL — Konfiguratsiya sozlamalari.
Barcha maxfiy qiymatlar .env faylidan o'qiladi.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    DATABASE_URL: str = "sqlite:///./gayrat_school.db"

    JWT_SECRET_KEY: str = "dev-secret-change-me"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    TELEGRAM_BOT_TOKEN: str = ""
    BACKEND_BASE_URL: str = "http://localhost:8000"

    OTP_EXPIRE_MINUTES: int = 5


settings = Settings()
