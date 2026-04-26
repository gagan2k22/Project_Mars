"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                            OPEX MANAGER v3.0.0                                ║
║                                                                                ║
║  Project Architect & Lead Developer: Gagan Sharma                            ║
║  Copyright © 2026 Gagan Sharma. All Rights Reserved.                         ║
║                                                                                ║
║  This codebase was designed, architected, and implemented under the           ║
║  direction and authorship of Gagan Sharma. The system architecture,          ║
║  database design, API structure, and business logic are original works.      ║
║                                                                                ║
║  Unauthorized use, reproduction, modification, or redistribution of this      ║
║  software or any portion thereof without explicit written permission from     ║
║  Gagan Sharma is strictly prohibited and constitutes intellectual property   ║
║  infringement.                                                                ║
║                                                                                ║
║  For licensing inquiries: Contact Gagan Sharma                                ║
╚══════════════════════════════════════════════════════════════════════════════╝

SYSTEM SIGNATURE: OPEX_MANAGER_ARCHITECTED_BY_GAGAN_SHARMA_2026
"""

"""
backend/app/utils/config.py
Enhanced Configuration for OPEX Manager — Production-ready with hard security guards
"""
import os
import sys
from pathlib import Path
from pydantic_settings import BaseSettings
from typing import List
from app.utils.constants import FiscalYear

# Base directory of the project
BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent

# Weak default secret that MUST be changed in production
_DEFAULT_JWT_SECRET = "opex-admin-secret-key-2024-CHANGE-ME"

class Settings(BaseSettings):
    # Base directory
    BASE_DIR: Path = BASE_DIR

    # Environment  ("development" | "production" | "staging")
    NODE_ENV: str = os.getenv("NODE_ENV", "development")

    # Server
    PORT: int = 8000
    HOST: str = "0.0.0.0"

    # Database
    # Use absolute path to ensure no ambiguity on Windows
    DB_PATH: Path = BASE_DIR / "backend" / "opex.db"
    DATABASE_URL: str = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'backend' / 'opex.db'}")
    ALLOW_SQLITE_FALLBACK: bool = os.getenv("ALLOW_SQLITE_FALLBACK", "true").lower() == "true"

    # Connection pool settings (PostgreSQL)
    DB_POOL_SIZE: int = int(os.getenv("DB_POOL_SIZE", "10"))
    DB_MAX_OVERFLOW: int = int(os.getenv("DB_MAX_OVERFLOW", "20"))
    DB_POOL_TIMEOUT: int = int(os.getenv("DB_POOL_TIMEOUT", "30"))
    DB_POOL_RECYCLE: int = int(os.getenv("DB_POOL_RECYCLE", "1800"))

    # JWT — single source of truth
    JWT_SECRET: str = os.getenv("JWT_SECRET", _DEFAULT_JWT_SECRET)
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "480"))  # 8 hours

    # CORS — comma-separated origins from environment
    CORS_ORIGINS: str = os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000,http://127.0.0.1:8000"
    )

    # WebSocket Settings
    WS_MAX_CONNECTIONS_PER_USER: int = 5
    WS_HEARTBEAT_INTERVAL: int = 30   # seconds
    WS_TOKEN_REVALIDATION_INTERVAL: int = 300  # 5 minutes

    # Paths
    LOG_DIR: Path = BASE_DIR / "backend" / "logs"
    UPLOAD_DIR: Path = BASE_DIR / "backend" / "uploads"

    # File uploads
    MAX_FILE_SIZE_MB: int = int(os.getenv("MAX_FILE_SIZE_MB", "20"))
    ALLOWED_EXTENSIONS: str = ".xlsx,.xls"

    # App Specific
    DEFAULT_FY: str = FiscalYear.DEFAULT

    class Config:
        env_file = ".env"
        case_sensitive = False   # Windows env vars are case-insensitive
        extra = "allow"


settings = Settings()

# ── Normalize CORS_ORIGINS ────────────────────────────────────────────────────
try:
    if isinstance(settings.CORS_ORIGINS, str):
        settings.CORS_ORIGINS = [s.strip() for s in settings.CORS_ORIGINS.split(",") if s.strip()]
except Exception:
    settings.CORS_ORIGINS = []

# ── Ensure required directories exist ────────────────────────────────────────
for _dir in (settings.LOG_DIR, settings.UPLOAD_DIR):
    try:
        _dir.mkdir(parents=True, exist_ok=True)
        # Verify the directory is writable
        _test_file = _dir / ".write_test"
        _test_file.touch()
        _test_file.unlink()
    except OSError as _e:
        # Non-fatal at import time; log when logger is available
        print(f"WARNING: Cannot write to {_dir}: {_e}", file=sys.stderr)

# ── Security guards ───────────────────────────────────────────────────────────
_IS_PROD = settings.NODE_ENV == "production"

if _IS_PROD:
    _warnings: List[str] = []

    if settings.JWT_SECRET == _DEFAULT_JWT_SECRET:
        _warnings.append(
            "JWT_SECRET is still the default value. "
            "Set a strong random value via the JWT_SECRET environment variable."
        )

    if len(settings.JWT_SECRET) < 32:
        _warnings.append(
            f"JWT_SECRET is short ({len(settings.JWT_SECRET)} chars). "
            "Consider using at least 32 characters."
        )

    if "sqlite" in settings.DATABASE_URL.lower() and not settings.ALLOW_SQLITE_FALLBACK:
        _warnings.append(
            "Running with SQLite. For multi-user concurrent deployments consider PostgreSQL."
        )

    if _warnings:
        print("\n" + "=" * 60, file=sys.stderr)
        print("NOTICE: Security recommendations for this deployment:", file=sys.stderr)
        for _w in _warnings:
            print(f"  ! {_w}", file=sys.stderr)
        print("=" * 60 + "\n", file=sys.stderr)
        # NOTE: startup is NOT blocked — app continues running

# ── PostgreSQL connectivity check + optional SQLite fallback ──────────────────
if "postgresql" in settings.DATABASE_URL.lower():
    try:
        import psycopg2
        from urllib.parse import urlparse
        _parsed = urlparse(settings.DATABASE_URL)
        _conn = psycopg2.connect(
            host=_parsed.hostname or "localhost",
            port=_parsed.port or 5432,
            user=_parsed.username,
            password=_parsed.password,
            database=_parsed.path.lstrip("/") if _parsed.path else None,
            connect_timeout=3,
        )
        _conn.close()
    except Exception as _pg_err:
        if settings.ALLOW_SQLITE_FALLBACK:
            print(
                f"WARNING: PostgreSQL connection failed ({_pg_err}). "
                "Falling back to SQLite.",
                file=sys.stderr
            )
            settings.DATABASE_URL = f"sqlite:///{settings.DB_PATH}"
        else:
            print(
                f"FATAL: PostgreSQL is required but connection failed: {_pg_err}",
                file=sys.stderr
            )
            sys.exit(1)

# ── Startup log (logger imported last to avoid circular import) ───────────────
try:
    from app.utils.logger import logger
    logger.info(f"Environment  : {settings.NODE_ENV}")
    logger.info(f"Database     : {settings.DATABASE_URL}")
    logger.info(f"Default FY   : {settings.DEFAULT_FY}")
    logger.info(f"CORS Origins : {settings.CORS_ORIGINS}")
    logger.info(f"Token expiry : {settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES} min")
except Exception:
    pass  # Logger not yet initialized; startup messages printed above
