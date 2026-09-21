"""Vercel ASGI entrypoint."""
import sys
from pathlib import Path

# Vercel may execute this module with /api as the first import location.
# Explicitly expose the backend package so ``from app...`` is stable.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.main import app  # noqa: F401
