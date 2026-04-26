"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                            OPEX MANAGER v3.0.0                                ║
║  Project Architect & Lead Developer: Gagan Sharma                            ║
║  Copyright © 2026 Gagan Sharma. All Rights Reserved.                         ║
╚══════════════════════════════════════════════════════════════════════════════╝
SYSTEM SIGNATURE: OPEX_MANAGER_ARCHITECTED_BY_GAGAN_SHARMA_2026

backend/app/routers/reports.py
─────────────────────────────────────────────────────────────────────
API-first, config-driven dashboard reporting.

Architecture:
 ┌─────────────────┐      ┌─────────────────────┐      ┌──────────┐
 │  Route Handler  │ ───▶ │  MetricsService      │ ───▶ │  DB      │
 └─────────────────┘      └─────────────────────┘      └──────────┘
         │                         │
         ▼                         ▼
  Param Validation           Cache(TTL=settings)
  Audit Logging              Typed Settings Schema
"""

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func, text
from app.database import get_db
from app.models.schemas import (
    FYFinancials, ServiceMaster, ActualApproval,
    POEntityMaster, SystemSetting, AuditLog
)
from app.services.metrics_service import MetricsService
from app.utils.cache import cache_get, cache_set, invalidate_cache, get_cache_stats
from app.utils.settings_schema import DashboardSettings
from datetime import datetime
import re
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

# ─── Global cache TTL (read from first load, updated on settings change) ─────
_DEFAULT_TTL = 300


# ─────────────────────────────────────────────────────────────────────────────
# Private helpers
# ─────────────────────────────────────────────────────────────────────────────
def _resolve_entity(db: Session, entityId: str | None) -> str | None:
    if not entityId or entityId == 'all':
        return None
    try:
        eid = int(entityId)
        e = db.query(POEntityMaster).filter(POEntityMaster.id == eid).first()
        return e.entity_name if e else None
    except ValueError:
        return entityId.replace("derived_", "") if entityId.startswith("derived_") else entityId


def _cache_key(route: str, entity: str | None, fy: str | None, **extras) -> str:
    return f"dashboard:{route}:{entity or 'all'}:{fy or 'all'}:{':'.join(str(v) for v in extras.values())}"


def _audit_setting_change(db: Session, key: str, old_val: str, new_val: str, user_id: int | None = None) -> None:
    """Fix #6: Audit log every settings change."""
    try:
        log = AuditLog(
            user_id=user_id or 0,
            table_name="system_settings",
            record_id=0,
            field_name=key,
            old_value=old_val,
            new_value=new_val,
            timestamp=datetime.now()
        )
        db.add(log)
        db.commit()
        logger.info(f"AUDIT: Setting '{key}' changed from '{old_val}' to '{new_val}' by user {user_id}")
    except Exception as e:
        db.rollback()
        logger.warning(f"Failed to write audit log for setting change: {e}")


# ─────────────────────────────────────────────────────────────────────────────
# GET /reports/available-fys
# ─────────────────────────────────────────────────────────────────────────────
@router.get("/available-fys")
async def get_available_fys(db: Session = Depends(get_db)):
    cache_key = "dashboard:available-fys"
    cached = cache_get(cache_key)
    if cached is not None:
        return cached

    uids = db.query(ServiceMaster.uid).filter(ServiceMaster.uid.like('%FY%')).all()
    fys = set()
    for (uid,) in uids:
        if uid:
            match = re.search(r'(FY\d{2,4})', uid)
            if match:
                fys.add(match.group(1))

    if not fys:
        svc = MetricsService(db)
        settings = svc.settings
        now = datetime.now()
        if now.month >= settings.fiscal_start_month:
            fys.add(f"FY{str(now.year + 1)[2:]}")
        else:
            fys.add(f"FY{str(now.year)[2:]}")

    result = sorted(list(fys), reverse=True)
    cache_set(cache_key, result, ttl=3600)  # FYs change rarely → 1 hr TTL
    return result


# ─────────────────────────────────────────────────────────────────────────────
# GET /reports/available-entities
# ─────────────────────────────────────────────────────────────────────────────
@router.get("/available-entities")
async def get_available_entities(db: Session = Depends(get_db)):
    cache_key = "dashboard:available-entities"
    cached = cache_get(cache_key)
    if cached is not None:
        return cached

    entities = (
        db.query(ServiceMaster.po_entity)
        .filter(
            ServiceMaster.po_entity.isnot(None), 
            ServiceMaster.po_entity != '',
            ServiceMaster.deleted_at.is_(None),
            ServiceMaster.archived == False
        )
        .distinct().all()
    )
    result = [{"id": e[0], "entity_name": e[0]} for e in sorted(entities, key=lambda x: x[0])]
    cache_set(cache_key, result, ttl=1800)
    return result


# ─────────────────────────────────────────────────────────────────────────────
# GET /reports/operational-alerts
# ─────────────────────────────────────────────────────────────────────────────
@router.get("/operational-alerts")
async def get_operational_alerts(
    entityId: str = None,
    fy: str = None,
    db: Session = Depends(get_db)
):
    entity_name = _resolve_entity(db, entityId)
    cache_key   = _cache_key("alerts", entity_name, fy)
    cached = cache_get(cache_key)
    if cached is not None:
        return cached

    svc    = MetricsService(db)
    result = svc.get_operational_alerts(entity_name, fy)
    cache_set(cache_key, result, ttl=svc.settings.cache_ttl_seconds)
    return result


# ─────────────────────────────────────────────────────────────────────────────
# GET /reports/recent-activity
# ─────────────────────────────────────────────────────────────────────────────
@router.get("/recent-activity")
async def get_recent_activity(
    entityId: str = None,
    fy: str = None,
    # Fix #3: Validate and cap query param
    limit: int = Query(default=None, ge=1, le=100, description="Max rows — capped at 100"),
    db: Session = Depends(get_db)
):
    entity_name = _resolve_entity(db, entityId)
    cache_key   = _cache_key("activity", entity_name, fy, limit=limit)
    cached = cache_get(cache_key)
    if cached is not None:
        return cached

    svc    = MetricsService(db)
    result = svc.get_recent_activity(entity_name, fy, limit)
    cache_set(cache_key, result, ttl=svc.settings.cache_ttl_seconds)
    return result


# ─────────────────────────────────────────────────────────────────────────────
# GET /reports/settings  — read
# ─────────────────────────────────────────────────────────────────────────────
@router.get("/settings")
async def get_dashboard_settings(db: Session = Depends(get_db)):
    rows = db.query(SystemSetting).all()
    raw  = {r.key: r.value for r in rows}
    settings = DashboardSettings(
        fiscal_start_month=int(raw.get("fiscal_start_month", 4)),
        renewal_alert_days=int(raw.get("renewal_alert_days", 90)),
        top_vendor_limit=int(raw.get("top_vendor_limit", 10)),
        recent_activity_limit=int(raw.get("recent_activity_limit", 10)),
        enable_caching=raw.get("enable_caching", "true").lower() == "true",
        cache_ttl_seconds=int(raw.get("cache_ttl_seconds", 300)),
    )
    return settings.dict()


# ─────────────────────────────────────────────────────────────────────────────
# PATCH /reports/settings  — update with audit log
# ─────────────────────────────────────────────────────────────────────────────
@router.patch("/settings")
async def update_dashboard_settings(
    updates: dict,
    db: Session = Depends(get_db)
):
    """
    Fix #6: Audit-logged settings update.
    Example body: {"renewal_alert_days": 60}
    """
    ALLOWED_KEYS = {
        "fiscal_start_month", "renewal_alert_days", "top_vendor_limit",
        "recent_activity_limit", "enable_trend_fallback", "enable_caching", "cache_ttl_seconds"
    }
    results = {}
    for key, new_val in updates.items():
        if key not in ALLOWED_KEYS:
            raise HTTPException(status_code=400, detail=f"Unknown setting key: {key}")

        existing = db.query(SystemSetting).filter(SystemSetting.key == key).first()
        old_val  = existing.value if existing else None

        if existing:
            existing.value = str(new_val)
        else:
            db.add(SystemSetting(key=key, value=str(new_val)))

        db.commit()
        _audit_setting_change(db, key, old_val, str(new_val))
        results[key] = {"old": old_val, "new": str(new_val)}

    # Bust all dashboard caches when settings change
    busted = invalidate_cache("dashboard")
    logger.info(f"Settings updated → {results}. Busted {busted} cache keys.")
    return {"updated": results, "cache_cleared": busted}


# ─────────────────────────────────────────────────────────────────────────────
# GET /reports/cache-stats  — monitoring
# ─────────────────────────────────────────────────────────────────────────────
@router.get("/cache-stats")
async def get_cache_stats_endpoint():
    return get_cache_stats()


# ─────────────────────────────────────────────────────────────────────────────
# GET /reports/dashboard  — main endpoint
# ─────────────────────────────────────────────────────────────────────────────
@router.get("/dashboard")
async def get_dashboard_summary(
    entityId: str = None,
    fy: str = None,
    # Fix #3: validated & capped query param
    vendor_limit: int = Query(default=None, ge=1, le=50, description="Max vendors — hard capped at 50"),
    db: Session = Depends(get_db)
):
    entity_name = _resolve_entity(db, entityId)
    cache_key   = _cache_key("main", entity_name, fy, vl=vendor_limit)
    cached = cache_get(cache_key)
    if cached is not None:
        return cached

    svc = MetricsService(db)

    # Parallel-style computation (all queries in one service call)
    summary      = svc.get_summary(entity_name, fy)
    tower_data   = svc.get_tower_distribution(entity_name, fy)
    vendor_data  = svc.get_top_vendors(entity_name, fy, vendor_limit)
    bhead_data   = svc.get_budget_head_distribution(entity_name, fy)
    trend, htd   = svc.get_monthly_trend(entity_name, fy)
    renewals     = svc.get_pending_renewals(entity_name, fy)
    growth_pct   = svc.get_growth_pct(trend)

    result = {
        "summary": {**summary, "growthPct": growth_pct},
        "towerWise":       tower_data,
        "vendorWise":      vendor_data,
        "budgetHeadWise":  bhead_data,
        "monthlyTrend":    trend,
        "hasTrendData":    htd,
        "pendingRenewals": renewals,
        "config": {
            "fiscal_start_month": svc.settings.fiscal_start_month,
            "renewal_alert_days": svc.settings.renewal_alert_days,
            "top_vendor_limit":   svc.settings.top_vendor_limit,
        }
    }

    cache_set(cache_key, result, ttl=svc.settings.cache_ttl_seconds)
    return result
