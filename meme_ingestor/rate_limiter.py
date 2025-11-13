"""
Simple rate limiter to avoid hammering upstream meme sources.
"""

from __future__ import annotations

import threading
import time


class RateLimiter:
    """Enforces a minimum interval between requests."""

    def __init__(self, min_interval_seconds: float = 1.0):
        self.min_interval = max(min_interval_seconds, 0.0)
        self._lock = threading.Lock()
        self._last_ts = 0.0

    def wait(self) -> None:
        with self._lock:
            now = time.monotonic()
            elapsed = now - self._last_ts
            if elapsed < self.min_interval:
                time.sleep(self.min_interval - elapsed)
            self._last_ts = time.monotonic()
