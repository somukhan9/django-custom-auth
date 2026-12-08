"""Simple cache-backed rate limiting helpers."""

from __future__ import annotations

import time
from dataclasses import dataclass

from django.core.cache import cache


def get_client_ip(request) -> str:
    """Best-effort client IP extraction.

    Uses X-Forwarded-For when present (taking the left-most address) so the
    limiter works behind a reverse proxy. Falls back to REMOTE_ADDR.
    """
    forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "")


@dataclass
class RateLimitStatus:
    limited: bool
    remaining: int
    retry_after: int
    limit: int


def _window_key(key: str) -> str:
    return f"rl:{key}"


def hit(key: str, limit: int, window: int) -> RateLimitStatus:
    """Record a hit and return the current rate-limit status.

    Uses a fixed window stored in Django's cache. The window starts on the
    first hit and is refreshed when the limit is reached, so a lockout lasts
    ``window`` seconds from the attempt that triggered it. The caller is
    considered limited once the number of recorded hits reaches ``limit``.
    """
    cache_key = _window_key(key)
    now = time.time()
    data = cache.get(cache_key)

    if not data or data.get("reset_at", 0) <= now:
        data = {"count": 0, "reset_at": now + window}

    data["count"] += 1
    count = int(data["count"])

    # When the limit is reached, ensure the lockout lasts a full window from
    # this moment (the attempt that crossed the threshold).
    if count >= limit:
        data["reset_at"] = now + window

    retry_after = max(0, int(data["reset_at"] - now))
    # Keep the entry until the window expires.
    cache.set(cache_key, data, timeout=max(retry_after, 1))

    return RateLimitStatus(
        limited=count >= limit,
        remaining=max(0, limit - count),
        retry_after=retry_after,
        limit=limit,
    )


def peek(key: str, limit: int, window: int) -> RateLimitStatus:
    """Check status without recording a hit."""
    cache_key = _window_key(key)
    now = time.time()
    data = cache.get(cache_key)
    if not data or data.get("reset_at", 0) <= now:
        return RateLimitStatus(limited=False, remaining=limit, retry_after=0, limit=limit)
    count = int(data.get("count", 0))
    retry_after = max(0, int(data["reset_at"] - now))
    return RateLimitStatus(
        limited=count >= limit,
        remaining=max(0, limit - count),
        retry_after=retry_after,
        limit=limit,
    )


def reset(key: str) -> None:
    """Clear the recorded hits for ``key``."""
    cache.delete(_window_key(key))
