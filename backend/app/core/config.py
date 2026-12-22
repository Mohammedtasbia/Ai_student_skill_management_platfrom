"""Application settings loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Centralized configuration for backend and AI engine integration."""

    APP_NAME: str = "SkillVista AI - Student Skill Management Platform"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    DATABASE_URL: str = (
        "postgresql+asyncpg://skillvista:skillvista_pass@localhost:5432/skillvista_db"
    )
    DATABASE_SYNC_URL: str = (
        "postgresql+psycopg://skillvista:skillvista_pass@localhost:5432/skillvista_db"
    )

    JWT_SECRET_KEY: str = "dev-only-change-in-production-skillvista-ai-secret-key-2026"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    LLM_PROVIDER: str = "auto"
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"

    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.2:3b"
    OLLAMA_TEMPERATURE: float = 0.1
    OLLAMA_TIMEOUT_SECONDS: int = 90
    EMBEDDING_MODEL_NAME: str = "sentence-transformers/all-MiniLM-L6-v2"
    EMBEDDING_DIMENSION: int = 384

    # Optional SMTP & Scheduler Settings for Smart Reminders
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = "noreply@skillvista.ai"
    SMTP_USE_TLS: bool = True
    ENABLE_BACKGROUND_SCHEDULER: bool = True
    REMINDER_CHECK_INTERVAL_MINUTES: int = 15

    # Certificate Authority & Cryptographic Signing Settings
    CERTIFICATE_ISSUING_AUTHORITY: str = "SKILLVISTA AI \u2013 ASSESSMENT BOARD"
    CERTIFICATE_SIGNING_PRIVATE_KEY_PEM: str = ""
    CERTIFICATE_KEY_DIR: str = ""
    FRONTEND_PUBLIC_URL: str = "http://localhost:5173"

    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def active_llm_provider(self) -> str:
        mode = (self.LLM_PROVIDER or "auto").strip().lower()
        if mode in {"gemini", "ollama"}:
            return mode
        return "gemini" if self.GEMINI_API_KEY.strip() else "ollama"

    @property
    def active_llm_model(self) -> str:
        return self.GEMINI_MODEL if self.active_llm_provider == "gemini" else self.OLLAMA_MODEL


@lru_cache
def get_settings() -> Settings:
    return Settings()
