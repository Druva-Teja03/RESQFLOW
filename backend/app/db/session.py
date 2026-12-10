import asyncio
from collections.abc import AsyncGenerator
import os

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import settings
from app.db.base import Base

engine_kwargs = {
    "echo": settings.DEBUG,
    "future": True,
}

if settings.is_postgres:
    engine_kwargs["connect_args"] = settings.postgres_connect_args
    # Serverless (Vercel) + Supabase Transaction Pooler (PgBouncer) should use NullPool
    if os.getenv("VERCEL") or os.getenv("VERCEL_ENV") or settings.DB_POOL_MODE == "transaction":
        engine_kwargs["poolclass"] = NullPool
    else:
        engine_kwargs["pool_pre_ping"] = True
        engine_kwargs["pool_size"] = 5
        engine_kwargs["max_overflow"] = 10
else:
    engine_kwargs["poolclass"] = NullPool

engine = create_async_engine(settings.DATABASE_URL, **engine_kwargs)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)

_init_lock = asyncio.Lock()
_db_initialized = False


async def ensure_db_initialized() -> None:
    """
    Idempotently initialize schema and deterministic demo seed data.
    Ensures serverless cold starts work safely without duplicate seed records.
    """
    global _db_initialized
    if _db_initialized:
        return

    async with _init_lock:
        if _db_initialized:
            return
        import app.models  # noqa: F401
        from app.db.seed import seed_database

        async with engine.begin() as conn:
            if settings.is_postgres:
                await conn.execute(text("CREATE EXTENSION IF NOT EXISTS postgis;"))
            await conn.run_sync(Base.metadata.create_all)

        async with AsyncSessionLocal() as session:
            await seed_database(session)

        _db_initialized = True


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    await ensure_db_initialized()
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
