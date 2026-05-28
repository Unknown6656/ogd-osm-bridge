"""ASGI middlewares: request-id propagation and request timing.

Two layers, deliberately decoupled:

* :class:`RequestIDMiddleware` is concerned only with correlation. It
  surfaces ``X-Request-ID`` end-to-end so logs and traces line up.
* :class:`TimingMiddleware` records Prometheus metrics. It is safe to
  install without the request-id middleware but most deployments will
  install both.

Both classes deliberately use the raw ASGI protocol (Starlette's
:class:`~starlette.types.ASGIApp`) rather than ``BaseHTTPMiddleware`` so
streaming and websocket scopes pass through unchanged with minimal
overhead.
"""

from __future__ import annotations

import time
import uuid
from typing import Any

from starlette.types import ASGIApp, Message, Receive, Scope, Send
from structlog.contextvars import bind_contextvars, unbind_contextvars

from .metrics import request_duration, requests_total

REQUEST_ID_HEADER = "x-request-id"


def _route_template(scope: Scope) -> str:
    """Best-effort route template extraction.

    Starlette stamps ``scope['route']`` with the matched ``Route`` once
    routing has run. Before/outside the router we fall back to the raw
    path so metrics still record *something* useful.
    """
    route = scope.get("route")
    path: str | None = getattr(route, "path", None) if route is not None else None
    if path:
        return path
    raw_path = scope.get("path")
    return raw_path if isinstance(raw_path, str) else "unknown"


class RequestIDMiddleware:
    """Propagate ``X-Request-ID`` between clients, logs, and traces."""

    def __init__(self, app: ASGIApp, header_name: str = REQUEST_ID_HEADER) -> None:
        self.app = app
        self.header_name = header_name.lower()
        self._header_bytes = self.header_name.encode("latin-1")

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        incoming = _find_header(scope, self._header_bytes)
        request_id = incoming or uuid.uuid4().hex
        token = bind_contextvars(request_id=request_id)

        async def send_with_header(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = list(message.get("headers", []))
                # Drop any duplicate header the app set itself.
                headers = [h for h in headers if h[0].lower() != self._header_bytes]
                headers.append((self._header_bytes, request_id.encode("latin-1")))
                message = {**message, "headers": headers}
            await send(message)

        try:
            await self.app(scope, receive, send_with_header)
        finally:
            unbind_contextvars("request_id")
            # ``bind_contextvars`` returns a mapping of tokens for
            # newly-bound keys; reset them so contextvars do not leak
            # across requests in single-threaded test runs.
            _reset_tokens(token)


class TimingMiddleware:
    """Increment ``requests_total`` and record ``request_duration``."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        status_code: int = 500
        start = time.perf_counter()

        async def send_wrapper(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = int(message.get("status", 500))
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            elapsed = time.perf_counter() - start
            route = _route_template(scope)
            requests_total.labels(route=route, status=str(status_code)).inc()
            request_duration.labels(route=route).observe(elapsed)


def _find_header(scope: Scope, name: bytes) -> str | None:
    headers: list[tuple[bytes, bytes]] = list(scope.get("headers", []))
    for key, value in headers:
        if key.lower() == name:
            try:
                decoded: str = value.decode("latin-1")
            except UnicodeDecodeError:  # pragma: no cover - defensive
                return None
            return decoded
    return None


def _reset_tokens(token: Any) -> None:
    """Defensively reset the tokens returned by ``bind_contextvars``."""
    if isinstance(token, dict):
        # structlog returns ``{key: contextvars.Token}``; ``unbind_contextvars``
        # above already cleared the value, so nothing else to do.
        return


__all__ = ["REQUEST_ID_HEADER", "RequestIDMiddleware", "TimingMiddleware"]
