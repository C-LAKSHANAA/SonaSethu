"""Bounded retry helper for outbound HTTP calls (channels, speech, Lyzr)."""
from __future__ import annotations

import asyncio
import logging
from typing import Awaitable, Callable

import httpx

log = logging.getLogger(__name__)

RETRYABLE_STATUS = {429, 500, 502, 503, 504}


async def request_with_retry(
    call: Callable[[], Awaitable[httpx.Response]],
    *,
    attempts: int = 3,
    base_delay: float = 0.5,
    what: str = "request",
) -> httpx.Response:
    """Run ``call`` up to ``attempts`` times on timeouts, network errors, 429 and 5xx.

    Returns the last response (which may still be an error status); raises the
    last transport exception if every attempt failed at the network level.
    The delay grows exponentially and honours a numeric ``Retry-After``, capped.
    """
    last_exc: Exception | None = None
    response: httpx.Response | None = None
    for attempt in range(1, attempts + 1):
        try:
            response = await call()
            if response.status_code not in RETRYABLE_STATUS:
                return response
            log.warning("%s: HTTP %s (attempt %d/%d)", what, response.status_code, attempt, attempts)
        except (httpx.TimeoutException, httpx.TransportError) as exc:
            last_exc = exc
            log.warning("%s: %s (attempt %d/%d)", what, type(exc).__name__, attempt, attempts)
        if attempt < attempts:
            delay = base_delay * (2 ** (attempt - 1))
            if response is not None:
                retry_after = response.headers.get("retry-after", "")
                if retry_after.isdigit():
                    delay = max(delay, float(retry_after))
            await asyncio.sleep(min(delay, 8.0))
    if response is not None:
        return response
    assert last_exc is not None
    raise last_exc
