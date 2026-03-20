"""Rate limiter using a token-bucket algorithm.

This module provides per-client rate limiting for the inference gateway.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from threading import Lock

from src.utils.observability import RATE_LIMIT_HITS, get_logger

logger = get_logger(__name__)


@dataclass
class TokenBucket:
    """Token bucket rate limiter for a single client."""
    rate: float          # tokens per second
    burst: int           # maximum bucket size
    tokens: float = field(init=False)
    last_refill: float = field(init=False)
    _lock: Lock = field(default_factory=Lock, init=False, repr=False)

    def __post_init__(self) -> None:
        self.tokens = float(self.burst)
        self.last_refill = time.monotonic()

    def _refill(self) -> None:
        now = time.monotonic()
        elapsed = now - self.last_refill
        self.tokens = min(self.burst, self.tokens + elapsed * self.rate)
        self.last_refill = now

    def consume(self, n: int = 1) -> bool:
        """Try to consume *n* tokens. Returns True if allowed."""
        with self._lock:
            self._refill()
            if self.tokens >= n:
                self.tokens -= n
                return True
            return False


class RateLimiter:
    """Per-client rate limiter backed by token buckets.

    Parameters
    ----------
    rate : float
        Sustained requests per second per client.
    burst : int
        Maximum burst size per client.
    """

    def __init__(self, rate: float, burst: int) -> None:
        self.rate = rate
        self.burst = burst
        self._buckets: dict[str, TokenBucket] = {}
        self._lock = Lock()

    def _get_bucket(self, client_id: str) -> TokenBucket:
        if client_id not in self._buckets:
            with self._lock:
                if client_id not in self._buckets:
                    self._buckets[client_id] = TokenBucket(
                        rate=self.rate,
                        burst=self.burst,
                    )
        return self._buckets[client_id]

    def allow(self, client_id: str = "default") -> bool:
        """Return True if the request is allowed for *client_id*."""
        bucket = self._get_bucket(client_id)
        allowed = bucket.consume()
        if not allowed:
            RATE_LIMIT_HITS.labels(client_id=client_id).inc()
            logger.warning("rate_limited", client_id=client_id)
        return allowed

    def cleanup(self, max_age_seconds: float = 3600.0) -> int:
        """Remove stale buckets older than *max_age_seconds*. Returns count removed."""
        now = time.monotonic()
        to_remove = [
            cid
            for cid, bucket in self._buckets.items()
            if now - bucket.last_refill > max_age_seconds
        ]
        with self._lock:
            for cid in to_remove:
                del self._buckets[cid]
        return len(to_remove)
