"""
Rate limiting utility for authentication, invite, and AI/STT endpoints.
Provides a memory-bounded sliding window rate limiter.
"""
import os
import time
from collections import defaultdict
from fastapi import HTTPException, Request, status


class InMemoryRateLimiter:
    """Sliding-window in-memory rate limiter with bounded key pruning."""

    def __init__(
        self,
        max_requests: int = 10,
        window_seconds: int = 60,
        enabled: bool = True,
        max_keys: int = 10000,
    ):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.enabled = enabled
        self.max_keys = max_keys
        self.requests: dict[str, list[float]] = defaultdict(list)

    def _prune_stale(self, cutoff: float) -> None:
        stale_keys = [
            k for k, timestamps in self.requests.items()
            if not timestamps or timestamps[-1] <= cutoff
        ]
        for k in stale_keys:
            self.requests.pop(k, None)

    def check(self, key: str) -> None:
        if not self.enabled or os.environ.get("APP_ENV") in ("test", "testing"):
            return

        now = time.time()
        cutoff = now - self.window_seconds

        if len(self.requests) >= self.max_keys:
            self._prune_stale(cutoff)
            if len(self.requests) >= self.max_keys:
                self.requests.pop(next(iter(self.requests)), None)

        self.requests[key] = [t for t in self.requests[key] if t > cutoff]

        if len(self.requests[key]) >= self.max_requests:
            oldest = self.requests[key][0]
            retry_after = int(self.window_seconds - (now - oldest)) + 1
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Too many requests. Please try again in {max(1, retry_after)} seconds.",
                headers={"Retry-After": str(max(1, retry_after))},
            )

        self.requests[key].append(now)


def get_client_ip(request: Request) -> str:
    """
    Extract client IP safely.
    Uses X-Real-IP when set by reverse proxy (Nginx/Caddy), or the rightmost untrusted hop
    in X-Forwarded-For, falling back to direct socket peer IP.
    """
    if not request:
        return "127.0.0.1"
    real_ip = request.headers.get("x-real-ip")
    if real_ip and real_ip.strip():
        return real_ip.strip()
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        parts = [p.strip() for p in forwarded.split(",") if p.strip()]
        if parts:
            return parts[-1]
    return request.client.host if request.client else "127.0.0.1"


# Rate limiters across sensitive endpoints
login_limiter = InMemoryRateLimiter(max_requests=10, window_seconds=60)
register_limiter = InMemoryRateLimiter(max_requests=5, window_seconds=60)
invite_limiter = InMemoryRateLimiter(max_requests=15, window_seconds=60)
ai_limiter = InMemoryRateLimiter(max_requests=20, window_seconds=60)
