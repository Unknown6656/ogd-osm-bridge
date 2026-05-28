"""Structured logging configuration built on ``structlog``.

The configured pipeline always:

* merges any structlog contextvars (notably the ``request_id`` we bind
  from :class:`~osmpid_observability.middleware.RequestIDMiddleware`),
* injects ISO-8601 UTC timestamps and a log level name,
* records the logger name (``%(name)s`` equivalent),
* renders either compact one-line JSON (production) or coloured console
  output (development).

The function is safe to call repeatedly; the last call wins. Tests can
therefore reconfigure freely.
"""

from __future__ import annotations

import logging
import sys
from collections.abc import MutableMapping
from typing import Any

import structlog
from structlog.contextvars import (
    bind_contextvars,
    clear_contextvars,
    merge_contextvars,
    unbind_contextvars,
)
from structlog.stdlib import BoundLogger
from structlog.types import Processor


def configure_logging(level: str = "INFO", json: bool = True) -> None:
    """Configure structlog + stdlib logging.

    Args:
        level: Minimum log level (``DEBUG``, ``INFO``, ``WARNING`` ...).
        json: When ``True`` (default) renders one JSON object per line —
            the format scrapers and log aggregators expect. When
            ``False`` uses the developer-friendly console renderer.
    """
    numeric_level = logging.getLevelName(level.upper())
    if not isinstance(numeric_level, int):
        raise ValueError(f"unknown log level: {level!r}")

    # Reset stdlib root so re-configuration replaces handlers cleanly.
    root = logging.getLogger()
    for handler in list(root.handlers):
        root.removeHandler(handler)
    handler = logging.StreamHandler(stream=sys.stdout)
    handler.setLevel(numeric_level)
    root.addHandler(handler)
    root.setLevel(numeric_level)

    shared_processors: list[Processor] = [
        merge_contextvars,
        _add_log_level,
        _add_logger_name,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]

    renderer: Processor
    renderer = (
        structlog.processors.JSONRenderer()
        if json
        else structlog.dev.ConsoleRenderer(colors=False)
    )

    structlog.configure(
        processors=[*shared_processors, renderer],
        wrapper_class=structlog.make_filtering_bound_logger(numeric_level),
        context_class=dict,
        logger_factory=_NamedPrintLoggerFactory(file=sys.stdout),
        cache_logger_on_first_use=False,
    )


class _NamedPrintLogger(structlog.PrintLogger):
    """``PrintLogger`` variant that remembers its logger name."""

    def __init__(self, file: Any = None, name: str | None = None) -> None:
        super().__init__(file=file)
        self.name = name or "root"


class _NamedPrintLoggerFactory:
    """Factory producing :class:`_NamedPrintLogger` instances.

    structlog's :func:`structlog.get_logger` forwards the positional
    name argument here, so loggers carry the dotted module name end-to-end.
    """

    def __init__(self, file: Any = None) -> None:
        self._file = file

    def __call__(self, *args: Any) -> _NamedPrintLogger:
        name = args[0] if args else None
        return _NamedPrintLogger(file=self._file, name=name)


def _add_log_level(
    _logger: Any, method_name: str, event_dict: MutableMapping[str, Any]
) -> MutableMapping[str, Any]:
    """Add the lower-case method name as ``level`` to ``event_dict``.

    This is a tiny replacement for :func:`structlog.stdlib.add_log_level`
    that does not require a stdlib logger instance.
    """
    if method_name == "warn":
        method_name = "warning"
    event_dict["level"] = method_name
    return event_dict


def _add_logger_name(
    logger: Any, _method_name: str, event_dict: MutableMapping[str, Any]
) -> MutableMapping[str, Any]:
    """Add the bound logger's name (``logger.name``) when available."""
    name = getattr(logger, "name", None)
    if name:
        event_dict["logger"] = name
    return event_dict


def get_logger(name: str | None = None, **initial_values: Any) -> BoundLogger:
    """Return a structlog-bound logger, optionally pre-bound with values."""
    logger = structlog.get_logger(name) if name else structlog.get_logger()
    if initial_values:
        logger = logger.bind(**initial_values)
    return logger  # type: ignore[no-any-return]


__all__ = [
    "bind_contextvars",
    "clear_contextvars",
    "configure_logging",
    "get_logger",
    "unbind_contextvars",
]
