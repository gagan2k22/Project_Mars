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
backend/app/middleware/rate_limiter.py
Production-grade in-memory rate limiter with sliding window algorithm.

For multi-instance / cluster deployments, replace the in-memory store
with a Redis-backed solution (e.g. slowapi + redis-py).
"""
import asyncio
import os
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Dict, List, Set, Tuple, Optional

from fastapi import HTTPException, Request, status

# ── Trusted proxy IPs / CIDRs ─────────────────────────────────────────────────
# Only read the real client IP from X-Forwarded-For when the direct connection
# comes from one of these known proxy addresses.  Prevents IP-spoofing attacks.
_TRUSTED_PROXIES: Set[str] = {
    "127.0.0.1",
    "::1",
    # Add your load-balancer / reverse-proxy IPs here, e.g.:
    # "10.0.0.1",
}

# Additional trusted proxy IPs from environment (space-separated)
_env_proxies = os.getenv("TRUSTED_PROXY_IPS", "")
if _env_proxies:
    _TRUSTED_PROXIES.update(ip.strip() for ip in _env_proxies.split() if ip.strip())


class RateLimiter:
    """
    Sliding-window in-memory rate limiter.

    Data structure: {ip: [(timestamp, count), …]}
    A background coroutine prunes stale entries every 5 minutes to prevent
    unbounded memory growth.

    NOTE: This implementation is single-process only.
    Replace with Redis for clustered / multi-worker deployments.
    """

    def __init__(self) -> None:
        # {ip: sorted list of (datetime, count)}
        self._requests: Dict[str, List[Tuple[datetime, int]]] = defaultdict(list)
        self._cleanup_task: Optional[asyncio.Task] = None

    # ── IP extraction ─────────────────────────────────────────────────────────

    @staticmethod
    def _get_client_ip(request: Request) -> str:
        """
        Determine the real client IP.

        Rules:
        1. If the direct connection comes from a trusted proxy, the first entry
           in X-Forwarded-For is the real client IP.
        2. Otherwise, use the direct connection address (prevents spoofing).
        """
        direct_ip: str = (request.client.host if request.client else "unknown")

        forwarded = request.headers.get("X-Forwarded-For", "").strip()
        if forwarded and direct_ip in _TRUSTED_PROXIES:
            # First address in the chain is the original client
            real_ip = forwarded.split(",")[0].strip()
            return real_ip or direct_ip

        return direct_ip

    # ── Sliding-window logic ──────────────────────────────────────────────────

    def _window_count(self, ip: str, window_start: datetime) -> int:
        return sum(
            count for ts, count in self._requests[ip]
            if ts >= window_start
        )

    def _prune_ip(self, ip: str, window_start: datetime) -> None:
        self._requests[ip] = [
            (ts, c) for ts, c in self._requests[ip]
            if ts >= window_start
        ]

    async def check_rate_limit(
        self,
        request: Request,
        max_requests: int,
        window_minutes: int,
    ) -> Tuple[bool, int]:
        """
        Check whether the request is within the allowed rate.

        Returns:
            (is_allowed, remaining_requests_in_window)
        """
        ip = self._get_client_ip(request)
        now = datetime.utcnow()
        window_start = now - timedelta(minutes=window_minutes)

        # Prune stale entries for this IP
        self._prune_ip(ip, window_start)

        total = self._window_count(ip, window_start)

        if total >= max_requests:
            return False, 0

        self._requests[ip].append((now, 1))
        return True, max_requests - total - 1

    # ── Background cleanup ────────────────────────────────────────────────────

    async def _periodic_cleanup(self) -> None:
        """Remove expired entries from the entire requests store every 5 minutes."""
        while True:
            await asyncio.sleep(300)  # 5 minutes
            cutoff = datetime.utcnow() - timedelta(hours=1)
            stale_ips = []
            for ip, entries in list(self._requests.items()):
                fresh = [(ts, c) for ts, c in entries if ts >= cutoff]
                if fresh:
                    self._requests[ip] = fresh
                else:
                    stale_ips.append(ip)
            for ip in stale_ips:
                del self._requests[ip]

    def start_cleanup(self) -> None:
        """Schedule the background cleanup task (call once on app startup)."""
        if self._cleanup_task is None or self._cleanup_task.done():
            try:
                loop = asyncio.get_event_loop()
                self._cleanup_task = loop.create_task(self._periodic_cleanup())
            except RuntimeError:
                pass  # No running event loop at import time; task started on first request


# ── Singleton ─────────────────────────────────────────────────────────────────
rate_limiter = RateLimiter()


# ── FastAPI dependency functions ──────────────────────────────────────────────

async def login_rate_limit(request: Request) -> bool:
    """
    Rate limit for login — relaxed for local/intranet deployments.
    100 requests / 5 minutes / IP (effectively unlimited for normal use).
    """
    rate_limiter.start_cleanup()
    is_allowed, remaining = await rate_limiter.check_rate_limit(
        request, max_requests=100, window_minutes=5
    )
    if not is_allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts. Please wait a few minutes.",
        )
    request.state.rate_limit_remaining = remaining
    return True


async def password_reset_rate_limit(request: Request) -> bool:
    """
    Rate limit for password reset — relaxed for local/intranet deployments.
    """
    rate_limiter.start_cleanup()
    is_allowed, remaining = await rate_limiter.check_rate_limit(
        request, max_requests=50, window_minutes=10
    )
    if not is_allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many password reset requests. Please wait a few minutes.",
        )
    request.state.rate_limit_remaining = remaining
    return True


async def api_rate_limit(request: Request) -> bool:
    """
    General API rate limit — disabled for local/intranet group use.
    Returns True immediately (no throttling).
    """
    return True
