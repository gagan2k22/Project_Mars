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
backend/app/database.py
SQLAlchemy database configuration.
• SQLite  — WAL mode + foreign-key enforcement + optimised pragmas
• PostgreSQL — connection-pool tuning from settings
"""
from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from typing import Generator

from app.utils.config import settings
from app.utils.logger import logger

_IS_SQLITE = "sqlite" in settings.DATABASE_URL.lower()

# ── Engine creation ───────────────────────────────────────────────────────────

def _build_engine() -> Engine:
    if _IS_SQLITE:
        return create_engine(
            settings.DATABASE_URL,
            connect_args={"check_same_thread": False},
            # Single SQLite file — no pool needed
            poolclass=None if hasattr(__import__("sqlalchemy.pool", fromlist=["StaticPool"]),
                                       "StaticPool") else None,
        )
    else:
        return create_engine(
            settings.DATABASE_URL,
            pool_size=settings.DB_POOL_SIZE,
            max_overflow=settings.DB_MAX_OVERFLOW,
            pool_timeout=settings.DB_POOL_TIMEOUT,
            pool_recycle=settings.DB_POOL_RECYCLE,
            pool_pre_ping=True,          # Verify connections before use
            echo=settings.NODE_ENV == "development",
        )


engine = _build_engine()
logger.info(f"Database engine created: {'SQLite' if _IS_SQLITE else 'PostgreSQL'}")

# ── SQLite pragmas (WAL mode, foreign keys, optimal synchronous level) ────────

@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_conn, connection_record):
    """Apply performance and safety pragmas for every new SQLite connection."""
    if not _IS_SQLITE:
        return
    cursor = dbapi_conn.cursor()
    try:
        cursor.execute("PRAGMA journal_mode=WAL")       # Crash-safe write-ahead log
        cursor.execute("PRAGMA synchronous=NORMAL")     # Balance durability vs speed
        cursor.execute("PRAGMA foreign_keys=ON")        # Enforce FK constraints
        cursor.execute("PRAGMA temp_store=MEMORY")      # Temp tables in RAM
        cursor.execute("PRAGMA mmap_size=134217728")    # 128 MB memory-mapped I/O
        cursor.execute("PRAGMA cache_size=-32000")      # 32 MB page cache
    finally:
        cursor.close()

# ── Session factory ───────────────────────────────────────────────────────────

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    expire_on_commit=False,   # Avoid lazy-load errors after commit
)

Base = declarative_base()

# ── Dependency ────────────────────────────────────────────────────────────────

def get_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency that yields a database session and guarantees it is
    closed (returned to the pool) when the request finishes.

    Usage:
        db: Session = Depends(get_db)
    """
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
