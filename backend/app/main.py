from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any, Dict

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
from sqlalchemy import text

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.logging import logger
from app.db.session import AsyncSessionLocal, engine, ensure_db_initialized

limiter = Limiter(key_func=get_remote_address)


@asynccontextmanager
async def lifespan(_: FastAPI):
    logger.info("Starting RESQFLOW backend...")
    await ensure_db_initialized()
    logger.info("RESQFLOW backend ready.")
    yield
    await engine.dispose()
    logger.info("RESQFLOW backend shutdown complete.")


app = FastAPI(
    title="RESQFLOW API",
    description="Autonomous Emergency Response & Intelligent Supply Chain Logistics Platform",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(_: Request, exc: Exception) -> JSONResponse:
    logger.error(f"Unhandled server error: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected internal error occurred."},
    )


@app.get("/", tags=["Health"])
async def root() -> Dict[str, Any]:
    return {
        "service": settings.APP_NAME,
        "status": "running",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health", tags=["Health"])
@app.get("/api/health", tags=["Health"])
async def health_check() -> Dict[str, Any]:
    db_status = "ok"
    try:
        await ensure_db_initialized()
        async with AsyncSessionLocal() as db:
            await db.execute(text("SELECT 1"))
    except Exception as exc:
        logger.error(f"Health check DB error: {exc}")
        db_status = "unavailable"

    return {
        "status": "healthy" if db_status == "ok" else "degraded",
        "service": settings.APP_NAME,
        "environment": settings.APP_ENV,
        "database_mode": "postgres" if settings.is_postgres else "zero_db_sqlite_demo",
        "database": db_status,
        "ai_provider": "gemini" if settings.gemini_configured else "rule_based_fallback",
        "weather_provider": settings.WEATHER_PROVIDER,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


app.include_router(api_router, prefix=settings.API_V1_PREFIX)
