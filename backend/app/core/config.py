import os
from functools import lru_cache
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def default_sqlite_url() -> str:
    if os.getenv("VERCEL") or os.getenv("VERCEL_ENV"):
        return "sqlite+aiosqlite:////tmp/resqflow_demo.db"
    return "sqlite+aiosqlite:///./resqflow_local.db"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    APP_NAME: str = "RESQFLOW"
    APP_ENV: str = "development"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"

    DATABASE_URL: str = Field(
        default_factory=default_sqlite_url,
        description="Optional SQLAlchemy async database URL; defaults to zero-config SQLite demo storage.",
    )

    JWT_SECRET_KEY: str = "resqflow-demo-secret-key-change-in-production-min-32"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    JWT_ALGORITHM: str = "HS256"

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"

    GOOGLE_MAPS_SERVER_API_KEY: str = ""

    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    WEATHER_PROVIDER: str = "open_meteo"
    AI_PROVIDER: str = "gemini"
    SIMULATION_ENABLED: bool = True
    LOG_LEVEL: str = "INFO"

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def validate_database_url(cls, v: str) -> str:
        if not v or not str(v).strip():
            return default_sqlite_url()
        v_str = str(v).strip()
        if v_str.startswith("postgres://"):
            return v_str.replace("postgres://", "postgresql+asyncpg://", 1)
        if v_str.startswith("postgresql://"):
            return v_str.replace("postgresql://", "postgresql+asyncpg://", 1)
        return v_str

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def is_postgres(self) -> bool:
        return self.DATABASE_URL.startswith("postgresql")

    @property
    def gemini_configured(self) -> bool:
        return bool(self.GEMINI_API_KEY and self.GEMINI_API_KEY.strip())

    @property
    def google_maps_configured(self) -> bool:
        return bool(self.GOOGLE_MAPS_SERVER_API_KEY and self.GOOGLE_MAPS_SERVER_API_KEY.strip())


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
