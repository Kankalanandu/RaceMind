import math
import threading
import time
from collections import defaultdict, deque
from typing import Callable

from fastapi import HTTPException, Request, status
from racemind_config import settings


def extract_client_ip(request: Request) -> str:
    """Resolve client IP, honoring first proxy hop in X-Forwarded-For when present."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        first_hop = forwarded.split(",")[0].strip()
        if first_hop:
            return first_hop
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


class InMemorySlidingWindowLimiter:
    """
    Process-local sliding-window rate limiter for single-worker deployments.
    State resets on process restart and does not coordinate across multiple instances.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._events: dict[tuple[str, str], deque[float]] = defaultdict(deque)

    def check(self, bucket: str, key: str, max_requests: int, window_seconds: int) -> None:
        now = time.monotonic()
        cutoff = now - float(window_seconds)
        entry_key = (bucket, key)

        with self._lock:
            q = self._events[entry_key]
            while q and q[0] <= cutoff:
                q.popleft()

            if len(q) >= max_requests:
                oldest = q[0]
                retry_after = max(1, math.ceil(float(window_seconds) - (now - oldest)))
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many authentication requests. Please retry later.",
                    headers={
                        "Retry-After": str(retry_after),
                        "X-RateLimit-Limit": str(max_requests),
                        "X-RateLimit-Remaining": "0",
                    },
                )

            q.append(now)

    def reset(self) -> None:
        with self._lock:
            self._events.clear()


auth_rate_limiter = InMemorySlidingWindowLimiter()


def make_auth_rate_limit_dependency(
    bucket: str,
    limit_getter: Callable[[], int],
    window_getter: Callable[[], int],
):
    """Build a FastAPI dependency enforcing per-IP sliding-window limits on auth routes."""

    def _dependency(request: Request) -> None:
        client_ip = extract_client_ip(request)
        auth_rate_limiter.check(
            bucket=bucket,
            key=client_ip,
            max_requests=limit_getter(),
            window_seconds=window_getter(),
        )

    return _dependency


rate_limit_login = make_auth_rate_limit_dependency(
    bucket="auth_login",
    limit_getter=lambda: settings.AUTH_RATE_LIMIT_LOGIN_REQUESTS,
    window_getter=lambda: settings.AUTH_RATE_LIMIT_WINDOW_SECONDS,
)

rate_limit_register = make_auth_rate_limit_dependency(
    bucket="auth_register",
    limit_getter=lambda: settings.AUTH_RATE_LIMIT_REGISTER_REQUESTS,
    window_getter=lambda: settings.AUTH_RATE_LIMIT_WINDOW_SECONDS,
)
