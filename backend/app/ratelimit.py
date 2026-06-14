"""In-memory sliding-window rate limiter (per-IP + global).

Protects our backend and the shared provider quota (Groq free tier = 30 RPM / 100K TPD,
and each scoring request fans out to 2-4 LLM calls). Single-instance only — for multiple
workers/instances, back this with Redis.
"""
from __future__ import annotations

import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request

from .models.schemas import ApiError, ErrorCode
from .settings import get_settings

_WINDOW = 60.0  # seconds


class SlidingWindowLimiter:
    def __init__(self, limit: int, window: float = _WINDOW):
        self.limit = limit
        self.window = window
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str) -> float | None:
        """Return None if allowed, else seconds until a slot frees (retry-after)."""
        if self.limit <= 0:
            return None
        now = time.monotonic()
        with self._lock:
            q = self._hits[key]
            while q and now - q[0] >= self.window:
                q.popleft()
            if len(q) >= self.limit:
                return self.window - (now - q[0])
            q.append(now)
            return None


_s = get_settings()
_ip_limiter = SlidingWindowLimiter(_s.rate_limit_per_ip_per_min)
_global_limiter = SlidingWindowLimiter(_s.rate_limit_global_per_min)


def _too_many(retry_after: float):
    raise HTTPException(
        status_code=429,
        detail=ApiError(
            code=ErrorCode.rate_limited,
            message=f"Rate limit hit. Retry in ~{int(retry_after) + 1}s.",
        ).model_dump(),
        headers={"Retry-After": str(int(retry_after) + 1)},
    )


def rate_limit(request: Request) -> None:
    """FastAPI dependency: enforce per-IP then global limits."""
    ip = request.client.host if request.client else "unknown"
    for limiter, key in ((_ip_limiter, ip), (_global_limiter, "__global__")):
        wait = limiter.check(key)
        if wait is not None:
            _too_many(wait)
