"""Message-id deduplication so a redelivered webhook is never processed twice."""
from __future__ import annotations

import threading
import time
from collections import OrderedDict


class DedupStore:
    """Remembers message keys for ``ttl_seconds`` (bounded in size).

    ``first_time(key)`` is atomic: it returns True exactly once per key within
    the TTL, so concurrent redeliveries cannot both be processed.
    In production this should be backed by a shared store (Redis or the
    conversations table) when more than one worker runs.
    """

    def __init__(self, ttl_seconds: int = 24 * 3600, max_items: int = 50_000) -> None:
        self._ttl = ttl_seconds
        self._max = max_items
        self._seen: OrderedDict[str, float] = OrderedDict()
        self._lock = threading.Lock()

    def first_time(self, key: str, now: float | None = None) -> bool:
        now = time.monotonic() if now is None else now
        with self._lock:
            self._evict(now)
            if key in self._seen:
                return False
            self._seen[key] = now
            return True

    def _evict(self, now: float) -> None:
        while self._seen:
            oldest_key, ts = next(iter(self._seen.items()))
            if now - ts > self._ttl or len(self._seen) > self._max:
                self._seen.popitem(last=False)
            else:
                break
