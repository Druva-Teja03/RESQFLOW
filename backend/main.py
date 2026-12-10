"""Vercel Services FastAPI entrypoint exporting the RESQFLOW app."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.main import app  # noqa: E402

__all__ = ["app"]
