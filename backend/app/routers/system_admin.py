"""
app/routers/system_admin.py
─────────────────────────────────────────────────────────────────────
Fix #6: Role-based settings control
Fix #8: Config backup & recovery
Fix #10: Enhanced /health endpoint

Endpoints:
  GET  /api/admin/health          — detailed health check
  GET  /api/admin/config/backup   — export all settings to JSON
  POST /api/admin/config/restore  — restore settings from JSON
  GET  /api/admin/feature-flags   — list all feature flags
  GET  /api/admin/cache/stats     — cache observability
  POST /api/admin/cache/flush     — manual flush (admin only)
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.database import get_db, engine
from app.models.schemas import SystemSetting, User
from app.utils.cache import get_cache_stats, invalidate_cache
from app.utils.structured_logger import slog
from app.utils.feature_flags import FeatureFlags
from app.utils.security import decode_access_token
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from datetime import datetime
import json, os, platform

router   = APIRouter()
_bearer  = HTTPBearer(auto_error=False)

ADMIN_ROLES = {"admin", "superadmin", "ADMIN"}


# ─────────────────────────────────────────────────────────────────────────────
# Auth dependency — Fix #6: admin-only guard
# ─────────────────────────────────────────────────────────────────────────────
def require_admin(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer),
    db: Session = Depends(get_db)
) -> User:
    if not credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")

    payload = decode_access_token(credentials.credentials)
    if not payload:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    user_id = payload.get("id") or payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token has no user")

    user = db.query(User).filter(User.id == int(user_id), User.is_active == True).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    # Support both: User.role (string field) OR User.roles (relationship list)
    user_roles = set()
    if hasattr(user, "role") and user.role:
        user_roles.add(user.role)
    if hasattr(user, "roles") and user.roles:
        user_roles.update(r.name for r in user.roles if r.name)

    if not user_roles.intersection(ADMIN_ROLES):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Admin access required. Your roles: {list(user_roles) or ['none']}"
        )
    return user


# ─────────────────────────────────────────────────────────────────────────────
# GET /api/admin/health  — Fix #10: detailed health check
# ─────────────────────────────────────────────────────────────────────────────
@router.get("/health")
async def detailed_health(db: Session = Depends(get_db)):
    """
    Production health check — returns DB, cache, environment status.
    200 = healthy. 503 = degraded.
    """
    checks = {}
    overall = True

    # DB check
    try:
        db.execute(text("SELECT 1"))
        checks["database"] = {"status": "ok", "latency_ms": 0}
    except Exception as e:
        checks["database"] = {"status": "error", "detail": str(e)}
        overall = False

    # Cache check
    try:
        cs = get_cache_stats()
        checks["cache"] = {"status": "ok", **cs["metrics"]}
    except Exception as e:
        checks["cache"] = {"status": "error", "detail": str(e)}

    # Settings check
    try:
        count = db.query(SystemSetting).count()
        checks["settings"] = {"status": "ok", "count": count}
    except Exception as e:
        checks["settings"] = {"status": "error", "detail": str(e)}

    result = {
        "status":       "healthy" if overall else "degraded",
        "version":      "3.0.0",
        "timestamp":    datetime.utcnow().isoformat() + "Z",
        "environment":  os.getenv("NODE_ENV", "development"),
        "python":       platform.python_version(),
        "platform":     platform.system(),
        "checks":       checks,
    }

    http_status = 200 if overall else 503
    from fastapi.responses import JSONResponse
    return JSONResponse(content=result, status_code=http_status)


# ─────────────────────────────────────────────────────────────────────────────
# GET /api/admin/config/backup  — Fix #8: Export all settings to JSON
# ─────────────────────────────────────────────────────────────────────────────
@router.get("/config/backup")
async def export_config(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Download all system settings as JSON backup."""
    rows = db.query(SystemSetting).all()
    backup = {
        "backup_version": "1.0",
        "exported_at":    datetime.utcnow().isoformat() + "Z",
        "exported_by":    admin.username if hasattr(admin, "username") else str(admin.id),
        "settings": [
            {
                "key":         r.key,
                "value":       r.value,
                "description": r.description,
            }
            for r in rows
        ]
    }
    slog.info("config_backup_exported", user_id=admin.id, count=len(rows))
    from fastapi.responses import JSONResponse
    return JSONResponse(
        content=backup,
        headers={"Content-Disposition": f"attachment; filename=opex_config_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"}
    )


# ─────────────────────────────────────────────────────────────────────────────
# POST /api/admin/config/restore  — Fix #8: Restore from JSON backup
# ─────────────────────────────────────────────────────────────────────────────
@router.post("/config/restore")
async def restore_config(
    payload: dict,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """
    Restore settings from a JSON backup.
    Expects the same format as /config/backup.
    """
    settings_list = payload.get("settings", [])
    if not settings_list:
        raise HTTPException(status_code=400, detail="No settings in payload")

    restored = 0
    for item in settings_list:
        key = item.get("key")
        val = item.get("value")
        if not key or val is None:
            continue
        existing = db.query(SystemSetting).filter(SystemSetting.key == key).first()
        if existing:
            existing.value = str(val)
        else:
            db.add(SystemSetting(
                key=key, value=str(val),
                description=item.get("description", "")
            ))
        restored += 1

    db.commit()
    invalidate_cache("dashboard")  # Bust stale data
    slog.info("config_restored", user_id=admin.id, count=restored)
    return {"restored": restored, "cache_cleared": True}


# ─────────────────────────────────────────────────────────────────────────────
# GET /api/admin/feature-flags  — Fix #9
# ─────────────────────────────────────────────────────────────────────────────
@router.get("/feature-flags")
async def list_feature_flags(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    ff = FeatureFlags(db)
    return ff.all_flags()


@router.patch("/feature-flags/{flag_name}")
async def update_feature_flag(
    flag_name: str,
    body: dict,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """
    Update a feature flag.
    Body: {"value": "true" | "false" | "50"}
    """
    key = f"ff_{flag_name}" if not flag_name.startswith("ff_") else flag_name
    new_val = str(body.get("value", "false"))

    existing = db.query(SystemSetting).filter(SystemSetting.key == key).first()
    if existing:
        old_val = existing.value
        existing.value = new_val
    else:
        old_val = None
        db.add(SystemSetting(key=key, value=new_val, description=f"Feature flag: {flag_name}"))

    db.commit()
    slog.setting_change(key=key, old=old_val, new=new_val, user_id=admin.id)
    return {"flag": key, "old": old_val, "new": new_val}


# ─────────────────────────────────────────────────────────────────────────────
# GET /api/admin/cache/stats  — Fix #3
# ─────────────────────────────────────────────────────────────────────────────
@router.get("/cache/stats")
async def admin_cache_stats(admin: User = Depends(require_admin)):
    return get_cache_stats()


# ─────────────────────────────────────────────────────────────────────────────
# POST /api/admin/cache/flush  — manual flush (admin only)
# ─────────────────────────────────────────────────────────────────────────────
@router.post("/cache/flush")
async def flush_cache(
    body: dict = None,
    admin: User = Depends(require_admin)
):
    prefix = (body or {}).get("prefix", "")
    cleared = invalidate_cache(prefix)
    slog.info("manual_cache_flush", user_id=admin.id, prefix=prefix, cleared=cleared)
    return {"cleared": cleared, "prefix": prefix or "(all)"}
