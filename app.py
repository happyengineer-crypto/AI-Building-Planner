"""Zero-config FastAPI entrypoint for Vercel (no credit card required).

Adds backend/ to sys.path and exposes `app` from backend/main.py so Vercel's
native Python FastAPI preset detects and deploys the full app automatically.
"""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from main import app  # noqa: E402, F401
