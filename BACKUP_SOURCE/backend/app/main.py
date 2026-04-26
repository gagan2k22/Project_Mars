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
from app.routers import auth, budgets, reports, master, ui, audit, users, imports, notifications, admin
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

# Setup Templates
templates = Jinja2Templates(directory="app/templates")

# Compression Optimization
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Security & CORS setup
CORS_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:5174",
    "http://127.0.0.1:5174",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
]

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
from fastapi import WebSocket, WebSocketDisconnect, Query
from app.utils.websocket_manager import manager
from app.utils.security import decode_access_token
from app.database import SessionLocal

@app.websocket("/ws/notifications")
async def websocket_endpoint(websocket: WebSocket, token: str = Query(...)):
    user_id = None
    last_revalidation = datetime.now()
    
    try:
        # 1. Initial Authentication
        payload = decode_access_token(token)
        if not payload:
            logger.warning(f"WS Connection REJECTED: Invalid Token")
            await websocket.close(code=4001) # Policy Violation
            return
        
        user_id = payload.get("id") or payload.get("sub")
        if not user_id:
            logger.warning(f"WS Connection REJECTED: No User ID in payload")
            await websocket.close(code=4001)
            return
        
        user_id = int(user_id)

        # 2. Connect
        await manager.connect(websocket, user_id)
        
        # 3. Handle messages with periodic re-validation
        while True:
            try:
                # Use a timeout to enable periodic checks
                data = await asyncio.wait_for(
                    websocket.receive_text(), 
                    timeout=settings.WS_HEARTBEAT_INTERVAL
                )
                
                # Manual Heartbeat/Echo
                await websocket.send_json({"type": "HEARTBEAT", "status": "ok", "timestamp": datetime.now().isoformat()})
                
                # Periodic Token Re-validation (GAP 2 fix)
                if (datetime.now() - last_revalidation).total_seconds() > settings.WS_TOKEN_REVALIDATION_INTERVAL:
                    # We check if context still valid (requires original token or a way to verify)
                    # For WS, we can just re-decode the initial token to check expiry, 
                    # but usually, we want to check if user still exists/enabled in DB
                    db = SessionLocal()
                    try:
                        user = db.query(User).filter(User.id == user_id, User.is_active == True).first()
                        if not user:
                            logger.warning(f"WS Revalidation Failed: User {user_id} not found or disabled. Closing connection.")
                            await websocket.close(code=4001)
                            break
                        last_revalidation = datetime.now()
                    finally:
                        db.close()

            except asyncio.TimeoutError:
                # No data received in timeout period - send a ping
                try:
                    await websocket.send_json({"type": "PING"})
                except:
                    break
            
    except WebSocketDisconnect:
        if user_id:
            manager.disconnect(websocket, user_id)
    except Exception as e:
        logger.error(f"WebSocket Error for user {user_id}: {e}")
        if user_id:
            manager.disconnect(websocket, user_id)
        try:
            await websocket.close()
        except:
            pass

# System Signature (IP Protection)
SYSTEM_SIGNATURE = "OPEX_MANAGER_ARCHITECTED_BY_GAGAN_SHARMA_2026"
