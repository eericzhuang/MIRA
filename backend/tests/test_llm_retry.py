from __future__ import annotations

import pytest

from app.llm_retry import call_with_transient_retry, is_transient_llm_error


def test_transient_timeout_retries_then_succeeds() -> None:
    attempts = 0
    waits: list[float] = []

    def operation() -> str:
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            raise TimeoutError("request timed out")
        return "ok"

    assert call_with_transient_retry(
        operation, max_attempts=3, wait_seconds=2, sleep=waits.append
    ) == "ok"
    assert attempts == 3
    assert waits == [2, 2]


def test_final_transient_failure_is_raised() -> None:
    attempts = 0
    waits: list[float] = []

    def operation() -> None:
        nonlocal attempts
        attempts += 1
        raise ConnectionError("connection reset")

    with pytest.raises(ConnectionError):
        call_with_transient_retry(
            operation, max_attempts=2, wait_seconds=1, sleep=waits.append
        )
    assert attempts == 2
    assert waits == [1]


def test_non_transient_failure_is_not_retried() -> None:
    attempts = 0

    def operation() -> None:
        nonlocal attempts
        attempts += 1
        raise ValueError("invalid payload")

    with pytest.raises(ValueError, match="invalid payload"):
        call_with_transient_retry(operation, sleep=lambda _seconds: None)
    assert attempts == 1
    assert not is_transient_llm_error(ValueError("invalid payload"))


def test_invalid_retry_configuration_is_rejected() -> None:
    with pytest.raises(ValueError, match="max_attempts"):
        call_with_transient_retry(lambda: None, max_attempts=0)
    with pytest.raises(ValueError, match="wait_seconds"):
        call_with_transient_retry(lambda: None, wait_seconds=-1)
