"""Vercel Services FastAPI entrypoint exporting the RESQFLOW app."""

from app.main import app

__all__ = ["app"]
