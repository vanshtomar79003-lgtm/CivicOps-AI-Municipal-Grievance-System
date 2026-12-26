import os
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "CivicOps AI — Municipal Grievance Operations System"
    ENVIRONMENT: str = "development"
    DISCLAIMER: str = (
        "DEMO PROTOTYPE: This application is an unofficial educational/demonstration project "
        "and is NOT affiliated with or approved by any government authority. "
        "Sample records are clearly marked as demo data."
    )

    DATABASE_URL: str = "postgresql://civic_admin:civic_dev_password_change_me@localhost:5432/civic_grievance"
    ALLOW_SQLITE_FALLBACK: bool = True
    SQLITE_FALLBACK_PATH: str = str(BACKEND_DIR / "civic_grievance_demo.db")

    SECRET_KEY: str = "civicops-demo-secret-change-in-production-min-32-chars-2026"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.0-flash"
    FORCE_SIMULATED_AI: bool = False

    MAX_UPLOAD_MB: int = 5
    UPLOAD_DIR: str = str(BACKEND_DIR / "uploads")
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    # Simulated failure toggles (for transparent demo/testing of Scenario 6)
    SIMULATE_AI_FAILURE: bool = False
    SIMULATE_DB_FAILURE: bool = False

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def upload_path(self) -> Path:
        path = Path(self.UPLOAD_DIR)
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def gemini_configured(self) -> bool:
        return bool(self.GEMINI_API_KEY and self.GEMINI_API_KEY.strip() and not self.FORCE_SIMULATED_AI)


settings = Settings()
