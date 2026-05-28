"""Logging configuration tests."""

from __future__ import annotations

import io
import json
import logging
from contextlib import redirect_stdout

import pytest
import structlog
from osmpid_observability import configure_logging, get_logger
from osmpid_observability.logging import (
    bind_contextvars,
    clear_contextvars,
    unbind_contextvars,
)


def _capture_log(emit: object) -> str:
    """Run ``emit`` with stdout captured and return what was written."""
    buf = io.StringIO()
    with redirect_stdout(buf):
        emit()  # type: ignore[operator]
    return buf.getvalue()


def test_configure_logging_emits_json_lines() -> None:
    configure_logging(level="DEBUG", json=True)
    log = get_logger("osmpid.test")

    output = _capture_log(lambda: log.info("hello", foo="bar"))
    assert output, "expected log output on stdout"
    payload = json.loads(output.strip().splitlines()[-1])
    assert payload["event"] == "hello"
    assert payload["foo"] == "bar"
    assert payload["level"] == "info"
    assert payload["logger"] == "osmpid.test"
    assert "timestamp" in payload


def test_configure_logging_binds_request_id() -> None:
    configure_logging(level="INFO", json=True)
    log = get_logger("osmpid.req")

    bind_contextvars(request_id="abc-123")
    try:
        output = _capture_log(lambda: log.warning("event"))
    finally:
        unbind_contextvars("request_id")

    payload = json.loads(output.strip().splitlines()[-1])
    assert payload["request_id"] == "abc-123"
    assert payload["level"] == "warning"


def test_clear_contextvars_strips_request_id() -> None:
    configure_logging(level="INFO", json=True)
    log = get_logger()

    bind_contextvars(request_id="x")
    clear_contextvars()
    output = _capture_log(lambda: log.info("clean"))
    payload = json.loads(output.strip().splitlines()[-1])
    assert "request_id" not in payload


def test_configure_logging_console_renderer() -> None:
    configure_logging(level="INFO", json=False)
    log = get_logger("dev")
    output = _capture_log(lambda: log.info("plain-text"))
    # Console output is not JSON; ensure it does NOT parse as JSON.
    with pytest.raises(json.JSONDecodeError):
        json.loads(output.strip().splitlines()[-1])
    assert "plain-text" in output


def test_configure_logging_rejects_unknown_level() -> None:
    with pytest.raises(ValueError):
        configure_logging(level="NOPE")


def test_get_logger_with_initial_values() -> None:
    configure_logging(level="INFO", json=True)
    log = get_logger("svc", component="api")
    output = _capture_log(lambda: log.info("hi"))
    payload = json.loads(output.strip().splitlines()[-1])
    assert payload["component"] == "api"


def test_reconfigure_replaces_handlers() -> None:
    configure_logging(level="DEBUG", json=True)
    first_handlers = list(logging.getLogger().handlers)
    configure_logging(level="INFO", json=False)
    second_handlers = list(logging.getLogger().handlers)
    assert len(second_handlers) == 1
    assert second_handlers != first_handlers


def test_structlog_is_configured_after_call() -> None:
    configure_logging(level="INFO", json=True)
    assert structlog.is_configured()
