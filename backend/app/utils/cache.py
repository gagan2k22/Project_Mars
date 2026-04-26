"""
app/utils/cache.py
─────────────────────────────────────────────────────────────────────
Thread-safe, async-compatible in-memory TTL cache with:
  - Hit/miss metrics for observability (#3)
  - Scoped invalidation (prefix-based) (#1)
  - Redis upgrade path (just swap the backend)
  - Structured log tagging

Redis migration: replace cache_get/cache_set with aioredis calls
and make them async. Interface is identical.
"""

import time
import threading
import hashlib
import json
import logging
from functools import wraps
from typing import Any, Optional
from dataclasses import dataclass, field
from datetime import datetime

logger = logging.getLogger(__name__)


# ─── Internal structures ──────────────────────────────────────────────────────
@dataclass
class CacheEntry:
    value: Any
    expires_at: float
    created_at: float = field(default_factory=time.time)
    key: str = ""


@dataclass
class CacheMetrics:
    """Fix #3: Track cache hit/miss rates."""
    hits: int = 0
    misses: int = 0
    sets: int = 0
    evictions: int = 0
    invalidations: int = 0

    @property
    def hit_rate(self) -> float:
        total = self.hits + self.misses
        return round((self.hits / total) * 100, 1) if total > 0 else 0.0

    def to_dict(self) -> dict:
        return {
            "hits": self.hits,
            "misses": self.misses,
            "hit_rate_pct": self.hit_rate,
            "sets": self.sets,
            "evictions": self.evictions,
            "invalidations": self.invalidations,
        }


_store: dict[str, CacheEntry] = {}
_lock = threading.RLock()   # Re-entrant — safe for nested calls
_metrics = CacheMetrics()


# ─── Core primitives ──────────────────────────────────────────────────────────
def _make_key(prefix: str, *args, **kwargs) -> str:
    raw = json.dumps({"a": list(args), "k": kwargs}, sort_keys=True, default=str)
    digest = hashlib.sha256(raw.encode()).hexdigest()[:16]
    return f"{prefix}:{digest}"


def cache_get(key: str) -> Optional[Any]:
    """Return cached value or None. Logs hit/miss for observability."""
    with _lock:
        entry = _store.get(key)
        if not entry:
            _metrics.misses += 1
            logger.debug(f"CACHE_MISS key={key}")
            return None
        if time.time() > entry.expires_at:
            _metrics.evictions += 1
            _metrics.misses += 1
            del _store[key]
            logger.debug(f"CACHE_EXPIRED key={key}")
            return None
        _metrics.hits += 1
        logger.debug(f"CACHE_HIT key={key}")
        return entry.value


def cache_set(key: str, value: Any, ttl: int = 300) -> None:
    with _lock:
        _store[key] = CacheEntry(value=value, expires_at=time.time() + ttl, key=key)
        _metrics.sets += 1


def invalidate_cache(prefix: str = "") -> int:
    """
    Fix #1: Scoped invalidation — delete all keys matching prefix.
    Call this when data changes (approval, new transaction, settings update).
    Returns count of keys deleted.
    """
    with _lock:
        keys = [k for k in _store if k.startswith(prefix)] if prefix else list(_store.keys())
        for k in keys:
            del _store[k]
        _metrics.invalidations += len(keys)
    if keys:
        logger.info(f"CACHE_INVALIDATED prefix='{prefix}' count={len(keys)}")
    return len(keys)


def invalidate_on_data_change(event: str = "data_write") -> int:
    """
    Fix #1: Smart invalidation triggered by business events:
     - "approval"    → invalidate alerts + activity + main dashboard
     - "transaction" → invalidate main + activity
     - "settings"    → invalidate everything

    Returns total keys cleared.
    """
    INVALIDATION_MAP = {
        "approval":    ["dashboard:alerts", "dashboard:activity", "dashboard:main"],
        "transaction": ["dashboard:main", "dashboard:activity"],
        "settings":    ["dashboard:"],   # prefix = clears all dashboard keys
        "data_write":  ["dashboard:"],
    }
    prefixes = INVALIDATION_MAP.get(event, ["dashboard:"])
    total = 0
    for prefix in prefixes:
        total += invalidate_cache(prefix)
    logger.info(f"CACHE_INVALIDATED_EVENT event='{event}' total_cleared={total}")
    return total


def get_cache_stats() -> dict:
    """Fix #3: Full observability — return cache metrics alongside store size."""
    with _lock:
        now = time.time()
        total = len(_store)
        expired = sum(1 for v in _store.values() if now > v.expires_at)
        return {
            "store": {
                "total_keys": total,
                "active_keys": total - expired,
                "expired_keys": expired,
            },
            "metrics": _metrics.to_dict(),
            "timestamp": datetime.now().isoformat(),
        }


def reset_cache_metrics() -> None:
    """Reset hit/miss counters (e.g. after deployment)."""
    global _metrics
    _metrics = CacheMetrics()


# ─── Decorator ────────────────────────────────────────────────────────────────
def cache_result(ttl: int = 300, key_prefix: str = "cache"):
    """
    Fix #2: Async-compatible decorator.
    Works on both sync and async functions.

    @cache_result(ttl=300, key_prefix="dashboard:alerts")
    async def get_operational_alerts(entity_id, fy):
        ...
    """
    def decorator(func):
        import asyncio

        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            filtered = [a for a in args if not hasattr(a, 'query')]
            key = _make_key(key_prefix, func.__name__, *filtered, **kwargs)
            cached = cache_get(key)
            if cached is not None:
                return cached
            result = await func(*args, **kwargs)
            cache_set(key, result, ttl)
            return result

        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            filtered = [a for a in args if not hasattr(a, 'query')]
            key = _make_key(key_prefix, func.__name__, *filtered, **kwargs)
            cached = cache_get(key)
            if cached is not None:
                return cached
            result = func(*args, **kwargs)
            cache_set(key, result, ttl)
            return result

        import asyncio
        wrapper = async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
        wrapper._cache_ttl = ttl
        wrapper._cache_prefix = key_prefix
        return wrapper
    return decorator
