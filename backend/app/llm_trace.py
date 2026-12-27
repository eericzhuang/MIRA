"""Minimal privacy-conscious LLM trace primitives.

Only operational metadata is retained. Raw prompts, completions, provider
exception messages, patient identifiers, and request payloads are intentionally
not accepted by this API.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import re
from time import monotonic
from typing import Callable, TypeVar

T = TypeVar("T")
_LABEL = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:/-]{0,79}$")


@dataclass(frozen=True)
class TraceRecord:
    operation: str
    model: str
    success: bool
    duration_ms: int
    error_type: str | None = None


class TraceRecorder:
    """In-memory recorder that stores metadata, never raw request content."""

    def __init__(self, sink: Callable[[TraceRecord], None] | None = None) -> None:
        self._records: list[TraceRecord] = []
        self._sink = sink

    @property
    def records(self) -> tuple[TraceRecord, ...]:
        return tuple(self._records)

    def run(self, operation: str, model: str, call: Callable[[], T]) -> T:
        if not isinstance(operation, str) or not _LABEL.fullmatch(operation):
            raise ValueError("operation must be a short, non-sensitive label")
        if not isinstance(model, str) or not _LABEL.fullmatch(model):
            raise ValueError("model must be a short, non-sensitive label")
        started = monotonic()
        try:
            result = call()
        except Exception as error:
            record = TraceRecord(
                operation=operation,
                model=model,
                success=False,
                duration_ms=max(0, int((monotonic() - started) * 1000)),
                error_type=type(error).__name__,
            )
            self._record(record)
            raise
        record = TraceRecord(
            operation=operation,
            model=model,
            success=True,
            duration_ms=max(0, int((monotonic() - started) * 1000)),
        )
        self._record(record)
        return result

    def _record(self, record: TraceRecord) -> None:
        self._records.append(record)
        if self._sink is not None:
            self._sink(record)

    def as_dicts(self) -> list[dict[str, object]]:
        return [asdict(record) for record in self._records]
