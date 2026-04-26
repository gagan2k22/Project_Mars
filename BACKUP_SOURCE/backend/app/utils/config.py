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
Enhanced Configuration for OPEX Manager
"""
import os
from pathlib import Path
from pydantic_settings import BaseSettings
from typing import List

# Base directory of the project
BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent

class Settings(BaseSettings):
    # Base directory
    BASE_DIR: Path = BASE_DIR
    
    # Environment
    NODE_ENV: str = os.getenv("NODE_ENV", "development")
    
    # Server
    PORT: int = 8000
    HOST: str = "0.0.0.0"
    
    # Database
    # We will use an absolute path to ensure no ambiguity on Windows
    DB_PATH: Path = BASE_DIR / "backend" / "opex.db"
    DATABASE_URL: str = f"sqlite:///{DB_PATH}"
    
    # JWT
    JWT_SECRET: str = os.getenv("JWT_SECRET", "opex-admin-secret-key-2024")
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 # 24 hours
    
    # CORS
    # In production, this should be set to the actual frontend URL via environment variable
    CORS_ORIGINS: List[str] = os.getenv(
        "CORS_ORIGINS", 
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000,http://127.0.0.1:8000"
    ).split(",")
    
    # WebSocket Settings
    WS_MAX_CONNECTIONS_PER_USER: int = 5
    WS_HEARTBEAT_INTERVAL: int = 30 # seconds
    WS_TOKEN_REVALIDATION_INTERVAL: int = 300 # 5 minutes
    
    # Paths
    LOG_DIR: Path = BASE_DIR / "backend" / "logs"
    UPLOAD_DIR: Path = BASE_DIR / "backend" / "uploads"
    
    # App Specific
    MAX_FILE_SIZE_MB: int = 20
    ALLOWED_EXTENSIONS: str = ".xlsx,.xls"
    DEFAULT_FY: str = "FY2025"
    
    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "allow"

settings = Settings()

# Ensure directories exist
settings.LOG_DIR.mkdir(parents=True, exist_ok=True)
settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# Security validation for production
if settings.NODE_ENV == "production":
    import warnings
    
    # Warn if using default JWT secret
    if settings.JWT_SECRET == "opex-admin-secret-key-2024":
        warnings.warn(
            "⚠️  SECURITY WARNING: Using default JWT_SECRET in production! "
            "Please set a strong, random JWT_SECRET environment variable.",
            RuntimeWarning,
            stacklevel=2
        )
    
    # Warn if JWT secret is too short
    if len(settings.JWT_SECRET) < 32:
        warnings.warn(
            "⚠️  SECURITY WARNING: JWT_SECRET is too short! "
            "Use at least 32 characters for production.",
            RuntimeWarning,
            stacklevel=2
        )
    
    # Warn if using SQLite in production
    if "sqlite" in settings.DATABASE_URL.lower():
        warnings.warn(
            "⚠️  PERFORMANCE WARNING: Using SQLite in production! "
            "Consider migrating to PostgreSQL or MySQL for better performance and concurrency.",
            RuntimeWarning,
            stacklevel=2
        )

# Log configuration on startup
from app.utils.logger import logger
logger.info(f"Environment: {settings.NODE_ENV}")
logger.info(f"Database: {settings.DATABASE_URL}")
logger.info(f"Default FY: {settings.DEFAULT_FY}")
logger.info(f"CORS Origins: {settings.CORS_ORIGINS}")
