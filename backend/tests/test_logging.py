import json
import logging

from app.core.logging import JsonFormatter, job_id_var, request_id_var


def _record(msg: str = "hello", **extra: object) -> logging.LogRecord:
    record = logging.LogRecord("app.test", logging.INFO, __file__, 1, msg, (), None)
    for key, value in extra.items():
        setattr(record, key, value)
    return record


def test_json_formatter_emits_one_json_object_with_context() -> None:
    rid, jid = request_id_var.set("req-123"), job_id_var.set("job-9")
    try:
        line = JsonFormatter().format(_record(page_count=3))
    finally:
        request_id_var.reset(rid)
        job_id_var.reset(jid)
    payload = json.loads(line)
    assert payload["message"] == "hello"
    assert payload["level"] == "INFO"
    assert payload["logger"] == "app.test"
    assert payload["request_id"] == "req-123"
    assert payload["job_id"] == "job-9"
    assert payload["page_count"] == 3
    assert "timestamp" in payload


def test_json_formatter_omits_absent_context_and_includes_exceptions() -> None:
    try:
        raise ValueError("boom")
    except ValueError:
        import sys

        record = logging.LogRecord(
            "app.test", logging.ERROR, __file__, 1, "failed", (), sys.exc_info()
        )
    payload = json.loads(JsonFormatter().format(record))
    assert "request_id" not in payload
    assert "ValueError: boom" in payload["exception"]


def test_json_formatter_preserves_non_ascii() -> None:
    payload = json.loads(JsonFormatter().format(_record("उत्तर पुस्तिका")))
    assert payload["message"] == "उत्तर पुस्तिका"
