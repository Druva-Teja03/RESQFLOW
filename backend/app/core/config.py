from functools import lru_cache
import os
from typing import Any, Dict, List
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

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
        description="PostgreSQL+PostGIS (Supabase) async URL, or SQLite fallback for local dev.",
    )
    DB_SSL: bool = True
    DB_POOL_MODE: str = "transaction"  # transaction (Supabase port 6543 / serverless) | session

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
            v_str = v_str.replace("postgres://", "postgresql+asyncpg://", 1)
        elif v_str.startswith("postgresql://"):
            v_str = v_str.replace("postgresql://", "postgresql+asyncpg://", 1)

        # Strip asyncpg-incompatible query params (e.g. sslmode, pgbouncer)
        if v_str.startswith("postgresql+asyncpg://"):
            parsed = urlparse(v_str)
            filtered_qs = [
                (k, val)
                for k, val in parse_qsl(parsed.query)
                if k.lower() not in ("sslmode", "pgbouncer", "supa")
            ]
            v_str = urlunparse(parsed._replace(query=urlencode(filtered_qs)))
        return v_str

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def is_postgres(self) -> bool:
        return self.DATABASE_URL.startswith("postgresql")

    @property
    def postgres_connect_args(self) -> Dict[str, Any]:
        if not self.is_postgres:
            return {}
        args: Dict[str, Any] = {
            # Required for Supabase PgBouncer transaction pooler (port 6543)
            "statement_cache_size": 0,
        }
        if self.DB_SSL and "localhost" not in self.DATABASE_URL and "127.0.0.1" not in self.DATABASE_URL:
            args["ssl"] = "require"
        return args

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
