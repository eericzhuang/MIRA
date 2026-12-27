from __future__ import annotations

import pytest

from app.llm_trace import TraceRecorder


def test_success_records_only_operational_metadata() -> None:
    recorder = TraceRecorder()
    assert recorder.run("completion", "test-model", lambda: "ok") == "ok"
    row = recorder.as_dicts()[0]
    assert row["operation"] == "completion"
    assert row["model"] == "test-model"
    assert row["success"] is True
    assert row["error_type"] is None
    assert "prompt" not in row
    assert "response" not in row


def test_failure_records_exception_type_not_message() -> None:
    recorder = TraceRecorder()

    def fail() -> None:
        raise RuntimeError("sensitive patient text must not be stored")

    with pytest.raises(RuntimeError, match="sensitive patient text"):
        recorder.run("completion", "test-model", fail)

    row = recorder.as_dicts()[0]
    assert row["success"] is False
    assert row["error_type"] == "RuntimeError"
    assert "sensitive" not in repr(row)
    assert "patient" not in repr(row)


def test_sink_receives_same_metadata_record() -> None:
    captured = []
    recorder = TraceRecorder(captured.append)
    recorder.run("embedding", "test-embedding", lambda: [0.1, 0.2])
    assert len(captured) == 1
    assert captured[0] == recorder.records[0]



def test_sensitive_trace_labels_are_rejected_before_call() -> None:
    recorder = TraceRecorder()
    called = False

    def operation() -> str:
        nonlocal called
        called = True
        return "should not run"

    with pytest.raises(ValueError, match="non-sensitive label"):
        recorder.run("patient Jane Doe", "test-model", operation)
    with pytest.raises(ValueError, match="non-sensitive label"):
        recorder.run("completion", "model with patient data", operation)
    assert called is False
    assert recorder.records == ()
