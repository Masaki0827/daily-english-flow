"""ASGI entry point.

Run with: uvicorn app.main:app --reload
"""

import logging
import os

from app.api.app import app


# Uvicorn attaches handlers only to its own loggers, so anything logged by the
# application (including the [timing] lines) is discarded unless the root logger
# is configured. This is a no-op when the host has already set up handlers.
logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)-7s %(name)s | %(message)s",
)

__all__ = ["app"]
