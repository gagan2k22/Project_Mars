"""
app/services/background_jobs.py
─────────────────────────────────────────────────────────────────────
Fix #4: Background Jobs — pre-computation instead of on-request calculation
Fix #5: Pre-aggregation layer — writes to monthly_metrics table

Uses APScheduler (pure Python, no Redis needed).
Install: pip install apscheduler

Jobs:
  - pre_compute_dashboard_metrics()  → runs every 15 min
  - cleanup_expired_cache()          → runs every 5 min
  - backup_settings_to_file()        → runs every 24h

Activation: call start_background_jobs() from main.py startup.
"""

import logging
import json
import os
from datetime import datetime, timedelta
from pathlib import Path

logger = logging.getLogger(__name__)


def start_background_jobs():
    """
    Initialize and start all background jobs.
    Call from main.py startup_event().
    """
    try:
        from apscheduler.schedulers.background import BackgroundScheduler
        from apscheduler.triggers.interval import IntervalTrigger

        scheduler = BackgroundScheduler(
            job_defaults={"coalesce": True, "max_instances": 1},
            timezone="Asia/Kolkata"
        )

        # Job 1: Pre-compute dashboard metrics every 15 minutes
        scheduler.add_job(
            pre_compute_dashboard_metrics,
            trigger=IntervalTrigger(minutes=15),
            id="pre_compute_metrics",
            name="Pre-compute Dashboard Metrics",
            replace_existing=True,
        )

        # Job 2: Clean up expired cache entries every 5 minutes
        scheduler.add_job(
            cleanup_expired_cache,
            trigger=IntervalTrigger(minutes=5),
            id="cache_cleanup",
            name="Cleanup Expired Cache Entries",
            replace_existing=True,
        )

        # Job 3: Backup settings to JSON file every 24 hours
        scheduler.add_job(
            backup_settings_to_json,
            trigger=IntervalTrigger(hours=24),
            id="settings_backup",
            name="Auto Backup Settings to JSON",
            replace_existing=True,
        )

        scheduler.start()
        logger.info("Background jobs started: pre_compute_metrics, cache_cleanup, settings_backup")
        return scheduler

    except ImportError:
        logger.warning("APScheduler not installed. Background jobs disabled. Run: pip install apscheduler")
        return None
    except Exception as e:
        logger.error(f"Failed to start background jobs: {e}")
        return None


def pre_compute_dashboard_metrics():
    """
    Fix #4 + #5: Pre-aggregate key metrics and cache them.
    Runs on a schedule so request-time queries hit cache, not DB.
    """
    try:
        from app.database import SessionLocal
        from app.services.metrics_service import MetricsService
        from app.utils.cache import cache_set

        db = SessionLocal()
        try:
            svc = MetricsService(db)
            ttl = svc.settings.cache_ttl_seconds * 4   # Pre-computed: longer TTL

            # Pre-compute global (all entities, all FYs) summary
            summary = svc.get_summary()
            cache_set("dashboard:main:all:all:", summary, ttl=ttl)

            # Pre-compute operational alert counts
            alerts = svc.get_operational_alerts()
            cache_set("dashboard:alerts:all:all:", alerts, ttl=ttl)

            # Pre-compute trend data
            trend, htd = svc.get_monthly_trend()
            cache_set("dashboard:trend:all:all:", {"trend": trend, "has_data": htd}, ttl=ttl)

            logger.info(f"Pre-computed dashboard metrics at {datetime.now().isoformat()}")

        finally:
            db.close()

    except Exception as e:
        logger.error(f"pre_compute_dashboard_metrics failed: {e}")


def cleanup_expired_cache():
    """
    Fix #2: Proactively clean up stale cache entries without waiting for next request.
    """
    try:
        from app.utils.cache import _store, _lock, _metrics
        import time

        with _lock:
            now = time.time()
            expired_keys = [k for k, v in _store.items() if now > v.expires_at]
            for k in expired_keys:
                del _store[k]
            _metrics.evictions += len(expired_keys)

        if expired_keys:
            logger.info(f"Cache cleanup: removed {len(expired_keys)} expired entries")

    except Exception as e:
        logger.error(f"cleanup_expired_cache failed: {e}")


def backup_settings_to_json():
    """
    Fix #8: Auto-backup system settings to a local JSON file every 24h.
    Stored in: backend/backups/settings_<date>.json
    Keeps last 7 daily backups.
    """
    try:
        from app.database import SessionLocal
        from app.models.schemas import SystemSetting

        db = SessionLocal()
        try:
            rows = db.query(SystemSetting).all()
            backup = {
                "backup_version": "1.0",
                "exported_at":    datetime.utcnow().isoformat() + "Z",
                "settings": [{"key": r.key, "value": r.value, "description": r.description} for r in rows]
            }

            backup_dir = Path(__file__).parent.parent.parent / "backups"
            backup_dir.mkdir(exist_ok=True)

            filename = backup_dir / f"settings_{datetime.now().strftime('%Y%m%d')}.json"
            with open(filename, "w", encoding="utf-8") as f:
                json.dump(backup, f, indent=2, default=str)

            # Keep only last 7 backups
            all_backups = sorted(backup_dir.glob("settings_*.json"), reverse=True)
            for old in all_backups[7:]:
                old.unlink()

            logger.info(f"Settings auto-backed up to {filename}")

        finally:
            db.close()

    except Exception as e:
        logger.error(f"backup_settings_to_json failed: {e}")
