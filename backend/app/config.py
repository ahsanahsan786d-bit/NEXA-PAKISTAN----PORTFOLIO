"""
Application configuration.

All values are sourced from environment variables so the same codebase
can run unmodified across local, staging, and production environments.
See .env.example for the full list of supported variables.
"""
import os
from datetime import timedelta


def _bool(val, default=False):
    if val is None:
        return default
    return str(val).strip().lower() in ("1", "true", "yes", "on")


class Config:
    # --- Core ---
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-change-me")
    ENV = os.environ.get("FLASK_ENV", "production")
    DEBUG = _bool(os.environ.get("FLASK_DEBUG"), default=False)

    # --- Database ---
    # Simple file-based SQLite by default (zero external services required).
    # Swap DATABASE_PATH for a managed Postgres connection string + a different
    # db.py adapter if you outgrow SQLite — the route/service layer is DB-agnostic.
    BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    DATABASE_PATH = os.environ.get(
        "DATABASE_PATH", os.path.join(BASE_DIR, "backend", "instance", "portfolio.db")
    )

    # --- Auth / JWT ---
    JWT_SECRET = os.environ.get("JWT_SECRET", SECRET_KEY)
    JWT_ALGORITHM = "HS256"
    JWT_EXPIRES = timedelta(hours=int(os.environ.get("JWT_EXPIRES_HOURS", "12")))

    # --- Admin seed account (used only by seed.py) ---
    ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "admin@example.com")
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "changeme123!")

    # --- CORS ---
    CORS_ORIGINS = [
        o.strip() for o in os.environ.get("CORS_ORIGINS", "*").split(",") if o.strip()
    ]

    # --- Rate limiting (in-memory, simple fixed-window) ---
    LOGIN_RATE_LIMIT = int(os.environ.get("LOGIN_RATE_LIMIT", "8"))       # attempts
    LOGIN_RATE_WINDOW_SECONDS = int(os.environ.get("LOGIN_RATE_WINDOW", "300"))  # 5 min

    # --- Pagination ---
    DEFAULT_PAGE_SIZE = 20
    MAX_PAGE_SIZE = 100

    # --- File uploads ---
    UPLOAD_DIR = os.environ.get(
        "UPLOAD_DIR", os.path.join(BASE_DIR, "frontend", "assets", "uploads")
    )
    UPLOAD_URL_PREFIX = os.environ.get("UPLOAD_URL_PREFIX", "/assets/uploads")
    MAX_CONTENT_LENGTH = int(os.environ.get("MAX_UPLOAD_MB", "8")) * 1024 * 1024  # Flask enforces this
    ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif", "svg"}
    ALLOWED_DOCUMENT_EXTENSIONS = {"pdf"}

    # --- Outbound email (contact form notifications) ---
    # If SMTP_HOST is unset, notification emails are skipped (and logged) rather
    # than raising — a misconfigured mailer should never break the contact form.
    SMTP_HOST = os.environ.get("SMTP_HOST")
    SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
    SMTP_USER = os.environ.get("SMTP_USER")
    SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD")
    SMTP_USE_TLS = _bool(os.environ.get("SMTP_USE_TLS"), default=True)
    MAIL_FROM = os.environ.get("MAIL_FROM", "portfolio@example.com")
    NOTIFY_EMAIL = os.environ.get("NOTIFY_EMAIL", ADMIN_EMAIL)

    # --- Logging ---
    LOG_DIR = os.environ.get("LOG_DIR", os.path.join(BASE_DIR, "backend", "logs"))
    LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO")
