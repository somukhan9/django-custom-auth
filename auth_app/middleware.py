"""Project-wide rate limiting middleware."""

from __future__ import annotations

from django.conf import settings
from django.http import HttpResponse

from .ratelimit import get_client_ip, hit


class GlobalRateLimitMiddleware:
    """Apply a coarse rate limit to every incoming request.

    This is a safety net for the whole project. More specific limits (such as
    the login lockout) are enforced in the relevant views.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        limit = int(getattr(settings, "GLOBAL_RATE_LIMIT", 100))
        window = int(getattr(settings, "GLOBAL_RATE_LIMIT_WINDOW", 60))
        if limit > 0:
            status = hit(f"global:{get_client_ip(request)}", limit=limit, window=window)
            if status.limited:
                response = HttpResponse(
                    "Too many requests. Please slow down and try again later.",
                    status=429,
                    content_type="text/plain; charset=utf-8",
                )
                response["Retry-After"] = str(status.retry_after)
                return response
        return self.get_response(request)
