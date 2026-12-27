"""Shared retry policy for transient model-provider transport failures.

This module deliberately avoids logging exception messages: provider errors can
sometimes echo request fragments, which may contain sensitive user content.
"""
from __future__ import annotations

import logging
import time
from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")

_TRANSIENT_STATUS_CODES = {408, 409, 425, 429, 500, 502, 503, 504}
_TRANSIENT_TEXT = (
    "request timed out",
    "timed out",
    "timeout",
    "connection error",
    "connection reset",
    "connection aborted",
    "temporarily unavailable",
    "rate limit",
    "too many requests",
    "bad gateway",
    "service unavailable",
    "gateway timeout",
    "internal server error",
)


def is_transient_llm_error(error: Exception) -> bool:
    """Return whether retrying the same request later is plausibly safe."""
    if isinstance(error, (TimeoutError, ConnectionError)):
        return True
    status_code = getattr(error, "status_code", None)
    if status_code in _TRANSIENT_STATUS_CODES:
        return True
    message = f"{error.__class__.__name__}: {error}".lower()
    return any(marker in message for marker in _TRANSIENT_TEXT)


def call_with_transient_retry(
    operation: Callable[[], T],
    *,
    max_attempts: int = 3,
    wait_seconds: float = 60.0,
    sleep: Callable[[float], None] = time.sleep,
    on_retry: Callable[[Exception, int, int, float], None] | None = None,
) -> T:
    """Run an operation up to max_attempts times, waiting between transient failures."""
    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")
    if wait_seconds < 0:
        raise ValueError("wait_seconds must be non-negative")

    for attempt in range(1, max_attempts + 1):
        try:
            return operation()
        except Exception as error:
            if not is_transient_llm_error(error) or attempt >= max_attempts:
                raise
            if on_retry is not None:
                on_retry(error, attempt, max_attempts, wait_seconds)
            else:
                logging.getLogger(__name__).warning(
                    "Transient provider failure (%s), attempt %s/%s; retrying in %.0f seconds",
                    type(error).__name__,
                    attempt,
                    max_attempts,
                    wait_seconds,
                )
            sleep(wait_seconds)

    raise RuntimeError("unreachable retry state")
