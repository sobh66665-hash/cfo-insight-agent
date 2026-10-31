from __future__ import annotations
import os
APP_ENV = os.getenv("APP_ENV", "development").strip().lower()
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./cfo_insight.db")
MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", "2097152"))
MAX_CSV_ROWS = int(os.getenv("MAX_CSV_ROWS", "5000"))
SESSION_SECRET = os.getenv("SESSION_SECRET")
if APP_ENV == "production" and not SESSION_SECRET:
    raise RuntimeError("SESSION_SECRET must be configured in production.")
if not SESSION_SECRET:
    SESSION_SECRET = "local-development-only-not-for-deployment"
