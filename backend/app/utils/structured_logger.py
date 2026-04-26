"""
app/utils/structured_logger.py
─────────────────────────────────────────────────────────────────────
Fix #3 / #10: Structured JSON logging for production observability.

Every log line is machine-parseable JSON so it can be ingested by:
  - ELK Stack (Elasticsearch + Kibana)
  - Grafana Loki
  - AWS CloudWatch
  - Azure Monitor

Usage:
    from app.utils.structured_logger import slog

    slog.info("cache_hit", key="dashboard:main", entity="JPM")
    slog.error("db_query_failed", error=str(e), route="/dashboard")
    slog.metric("api_latency", value=42.3, unit="ms", route="/dashboard")
"""

import json
import logging
import time
from datetime import datetime
from typing import Any


class StructuredLogger:
    """
    Thin wrapper around Python's logging that emits structured JSON.
    Falls back to plain text if JSON encoding fails.
    """

    def __init__(self, name: str = "opex"):
        self._log = logging.getLogger(name)

    def _emit(self, level: str, event: str, **fields) -> None:
        record = {
            "ts":    datetime.utcnow().isoformat() + "Z",
            "level": level,
            "event": event,
            **fields,
        }
        try:
            msg = json.dumps(record, default=str, ensure_ascii=False)
        except Exception:
            msg = str(record)

        getattr(self._log, level.lower(), self._log.info)(msg)

    def info(self, event: str, **fields)    -> None: self._emit("INFO",    event, **fields)
    def warning(self, event: str, **fields) -> None: self._emit("WARNING", event, **fields)
    def error(self, event: str, **fields)   -> None: self._emit("ERROR",   event, **fields)
    def debug(self, event: str, **fields)   -> None: self._emit("DEBUG",   event, **fields)

    def metric(self, name: str, value: Any, unit: str = "", **tags) -> None:
        """Emit a named numeric metric (Prometheus-style) as a structured log."""
        self._emit("INFO", "metric", metric=name, value=value, unit=unit, **tags)

    def api_request(self, method: str, path: str, status: int, latency_ms: float, **extra) -> None:
        self._emit("INFO", "api_request",
                   method=method, path=path, status=status,
                   latency_ms=round(latency_ms, 2), **extra)

    def cache_event(self, event_type: str, key: str, **extra) -> None:
        """Log cache hits/misses/invalidations consistently."""
        self._emit("DEBUG", f"cache_{event_type}", key=key, **extra)

    def setting_change(self, key: str, old: Any, new: Any, user_id: Any = None) -> None:
        """Audit-log a settings change."""
        self._emit("INFO", "setting_changed",
                   setting_key=key, old_value=old, new_value=new,
                   changed_by=user_id)


# ─── Singleton ────────────────────────────────────────────────────────────────
slog = StructuredLogger("opex")


# ─── Latency middleware helper ────────────────────────────────────────────────
class LatencyTracker:
    """Context manager to track and log API latency."""

    def __init__(self, route: str, method: str = "GET"):
        self.route = route
        self.method = method
        self.start = None

    def __enter__(self):
        self.start = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        elapsed_ms = (time.perf_counter() - self.start) * 1000
        if exc_type:
            slog.error("request_failed",
                       route=self.route, method=self.method,
                       latency_ms=round(elapsed_ms, 2), error=str(exc_val))
        else:
            slog.metric("api_latency", value=round(elapsed_ms, 2), unit="ms",
                        route=self.route, method=self.method)
