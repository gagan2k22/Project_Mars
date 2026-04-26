"""
OPEX Manager v3.0.0
Architect: Gagan Sharma
Copyright © 2026 Gagan Sharma. All Rights Reserved.

backend/app/main.py
Optimized FastAPI Application Entry Point
"""
import sys
import os
import asyncio
import json
from datetime import datetime

# ============================================================================
# UNICODE LOGGING FIX (MANDATORY FOR WINDOWS)
# ============================================================================
if sys.platform == "win32":
    # Force UTF-8 encoding for stdout and stderr to prevent UnicodeEncodeError
    # with emoji or special characters in many Windows consoles.
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except (AttributeError, Exception):
        # Fallback for older python environments if reconfigure is not available
        pass

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, Response
from app.database import engine, Base
from app.models.schemas import User
from app.routers import auth, budgets, reports, master, ui, audit, users, imports, notifications, admin, erp, boa_calculations, mars_ops
from app.routers import system_admin as sysadmin_router
from app.utils.config import settings
from app.utils.logger import logger
from app.middleware.performance import performance_monitoring
from app.middleware.rate_limiter import api_rate_limit
from fastapi import Depends

# ============================================================================
# CRITICAL STARTUP HEALTH CHECK & MIGRATIONS
# ============================================================================
def run_health_check_and_migrations():
    """Perform critical startup checks. Fail fast if anything is broken."""
    try:
        # 1. Database Connectivity Check
        logger.info("Startup Health Check: Verifying database connection...")
        from sqlalchemy import text
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        logger.info("Startup Health Check: Database connected")

        # 2. Run Migrations (DISABLED - PostgreSQL schema already created)
        # logger.info("Startup Health Check: Starting database migrations...")
        # from migrate import run_migrations
        # run_migrations()
        # logger.info("Startup Health Check: Migrations completed successfully")
        
    except Exception as e:
        logger.error(f"FATAL: Startup Health Check failed: {e}")
        import traceback
        logger.error(traceback.format_exc())
        # ABORT STARTUP ON CRITICAL FAILURE
        sys.exit(1)

run_health_check_and_migrations()
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="OPEX Manager", 
    version="3.0.0",
    description="Unified High-Performance OPEX Management System"
)

# Global flag to ensure scheduler only starts once
scheduler_started = False

@app.on_event("startup")
async def startup_event():
    global scheduler_started

    # 0. Seed default system settings (config-driven architecture)
    seed_default_settings()

    # 0b. Seed feature flag defaults
    try:
        from app.database import SessionLocal as _SL
        from app.utils.feature_flags import FeatureFlags
        _db = _SL()
        try:
            FeatureFlags.seed_defaults(_db)
            logger.info("Feature flags seeded/verified successfully")
        finally:
            _db.close()
    except Exception as e:
        logger.warning(f"Could not seed feature flags: {e}")

    # 0c. Start background jobs (pre-computation, cache cleanup, settings backup)
    try:
        from app.services.background_jobs import start_background_jobs
        start_background_jobs()
    except Exception as e:
        logger.warning(f"Background jobs not started: {e}")

    # 1. Start Backup Scheduler (Singleton Guard)
    if not scheduler_started:
        # Check if we are in the main process (Uvicorn reload spawns child)
        if os.environ.get("RUN_MAIN") == "true" or settings.NODE_ENV == "production":
            try:
                from app.services.backup_service import schedule_backups
                schedule_backups()
                logger.info("Automated backup scheduler started successfully")
                scheduler_started = True
            except Exception as e:
                logger.warning(f"Failed to start backup scheduler: {e}")
        else:
            logger.info("Backup scheduler skipped (reloading or child process)")


def seed_default_settings():
    """Insert default config keys into system_settings if they don't exist yet."""
    from app.database import SessionLocal
    from app.models.schemas import SystemSetting

    DEFAULTS = [
        ("fiscal_start_month",    "4",  "Fiscal year start month (1=Jan, 4=Apr for India)"),
        ("renewal_alert_days",    "90", "Days ahead to flag service renewal alerts"),
        ("top_vendor_limit",      "10", "Max vendors shown in Top Vendors chart"),
        ("recent_activity_limit", "10", "Max rows in Recent Expenditure Activity panel"),
    ]

    db = SessionLocal()
    try:
        for key, value, description in DEFAULTS:
            exists = db.query(SystemSetting).filter(SystemSetting.key == key).first()
            if not exists:
                db.add(SystemSetting(key=key, value=value, description=description))
        db.commit()
        logger.info("System settings seeded/verified successfully")
    except Exception as e:
        db.rollback()
        logger.warning(f"Could not seed system settings: {e}")
    finally:
        db.close()

# Setup Templates
templates = Jinja2Templates(directory="app/templates")

# Compression Optimization
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Security & CORS setup
CORS_ORIGINS = getattr(settings, 'CORS_ORIGINS', []) or []

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=[
        "Authorization",
        "Content-Type",
        "Accept",
        "Origin",
        "X-Requested-With",
    ],
    expose_headers=["Content-Disposition"],
)

# Performance Monitoring Middleware
app.middleware("http")(performance_monitoring)

# Security Headers Middleware
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    try:
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response
    except Exception as e:
        import traceback
        logger.error(f"Global Exception caught: {e}")
        logger.error(traceback.format_exc())
        from fastapi.responses import JSONResponse
        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": str(e)}
        )

# UI Routes (Registered first for routing priority)
app.include_router(ui.router, tags=["UI"])

# API Routes
app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(budgets.router, prefix="/api/budgets", tags=["budgets"])
app.include_router(reports.router, prefix="/api/reports", tags=["reports"], dependencies=[Depends(api_rate_limit)])
app.include_router(master.router, prefix="/api/master", tags=["master"], dependencies=[Depends(api_rate_limit)])
app.include_router(audit.router, prefix="/api/audit", tags=["audit"], dependencies=[Depends(api_rate_limit)])
app.include_router(users.router, prefix="/api", tags=["users"], dependencies=[Depends(api_rate_limit)])
app.include_router(imports.router, prefix="/api", tags=["imports"], dependencies=[Depends(api_rate_limit)])
app.include_router(notifications.router, prefix="/api", tags=["notifications"], dependencies=[Depends(api_rate_limit)])
app.include_router(admin.router, prefix="/api", tags=["admin"], dependencies=[Depends(api_rate_limit)])
app.include_router(erp.router, prefix="/api/erp", tags=["erp"], dependencies=[Depends(api_rate_limit)])
app.include_router(boa_calculations.router, prefix="/api", tags=["calculations", "boa"], dependencies=[Depends(api_rate_limit)])
app.include_router(mars_ops.router, prefix="/api", tags=["mars"], dependencies=[Depends(api_rate_limit)])
app.include_router(sysadmin_router.router, prefix="/api/admin", tags=["system-admin"])

@app.get("/api/health")
async def health():
    return {
        "status": "ok", 
        "version": "3.0.0", 
        "db": "connected",
        "environment": settings.NODE_ENV
    }

# ============================================================================
# WEBSOCKET SUPPORT (Notifications)
# ============================================================================
from fastapi import WebSocket, WebSocketDisconnect
from app.utils.websocket_manager import manager
from app.utils.security import decode_access_token
from app.database import SessionLocal

@app.websocket("/ws/notifications")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for real-time notifications.

    Authentication flow (token-in-message, NOT token-in-URL):
      1. Accept the connection unconditionally so we can exchange messages.
      2. Wait up to 10 s for the client's first JSON message: {"type": "auth", "token": "..."}
      3. Validate the token; close with code 4001 on failure.
      4. Register the authenticated connection with the connection manager.
      5. Enter the normal heartbeat / re-validation loop.

    This approach keeps the JWT out of server/proxy access logs.
    """
    user_id = None
    last_revalidation = datetime.now()

    # Step 1 — Accept the raw WebSocket connection before doing anything else.
    # We must accept before we can send or receive frames.
    await websocket.accept()

    try:
        # Step 2 — Wait for the auth message (10-second timeout)
        try:
            raw = await asyncio.wait_for(websocket.receive_text(), timeout=10.0)
            auth_msg = json.loads(raw)
        except asyncio.TimeoutError:
            await websocket.send_json({"type": "auth_error", "message": "Authentication timeout"})
            await websocket.close(code=4001)
            return
        except (json.JSONDecodeError, Exception):
            await websocket.send_json({"type": "auth_error", "message": "Invalid message format"})
            await websocket.close(code=4001)
            return

        if auth_msg.get("type") != "auth" or not auth_msg.get("token"):
            await websocket.send_json({
                "type": "auth_error",
                "message": "First message must be {\"type\": \"auth\", \"token\": \"...\"}"
            })
            await websocket.close(code=4001)
            return

        # Step 3 — Validate the token
        token = auth_msg["token"]
        payload = decode_access_token(token)
        if not payload:
            logger.warning("WS Connection REJECTED: Invalid or expired token")
            await websocket.send_json({"type": "auth_error", "message": "Invalid or expired token"})
            await websocket.close(code=4001)
            return

        user_id = payload.get("id") or payload.get("sub")
        if not user_id:
            logger.warning("WS Connection REJECTED: No user ID in token payload")
            await websocket.send_json({"type": "auth_error", "message": "Invalid token payload"})
            await websocket.close(code=4001)
            return

        user_id = int(user_id)

        # Step 4 — Register with the connection manager (already accepted above)
        await manager.connect(websocket, user_id)

        # Step 5 — Message loop with periodic DB re-validation
        while True:
            try:
                data = await asyncio.wait_for(
                    websocket.receive_text(),
                    timeout=settings.WS_HEARTBEAT_INTERVAL
                )
                # Echo heartbeat for any client ping
                await websocket.send_json({
                    "type": "HEARTBEAT",
                    "status": "ok",
                    "timestamp": datetime.now().isoformat()
                })

                # Periodic DB re-validation: ensure user still exists and is active
                if (datetime.now() - last_revalidation).total_seconds() > settings.WS_TOKEN_REVALIDATION_INTERVAL:
                    db = SessionLocal()
                    try:
                        user = db.query(User).filter(
                            User.id == user_id, User.is_active == True
                        ).first()
                        if not user:
                            logger.warning(
                                f"WS Revalidation: user {user_id} not found or disabled — closing"
                            )
                            await websocket.close(code=4001)
                            break
                        last_revalidation = datetime.now()
                    finally:
                        db.close()

            except asyncio.TimeoutError:
                # No data in the heartbeat window — send a server-side ping
                try:
                    await websocket.send_json({"type": "PING"})
                except Exception:
                    break

    except WebSocketDisconnect:
        if user_id:
            manager.disconnect(websocket, user_id)
    except Exception as e:
        logger.error(f"WebSocket error for user {user_id}: {e}")
        if user_id:
            manager.disconnect(websocket, user_id)
        try:
            await websocket.close()
        except Exception:
            pass

# System Signature (IP Protection)
SYSTEM_SIGNATURE = "OPEX_MANAGER_ARCHITECTED_BY_GAGAN_SHARMA_2026"
