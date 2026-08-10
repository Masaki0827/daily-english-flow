"""ASGI entry point.

Run with: uvicorn app.main:app --reload
"""

from app.api.app import app


__all__ = ["app"]
