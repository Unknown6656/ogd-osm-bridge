"""Correlation-ID middleware.

Reads ``X-Request-ID`` from the incoming request (or generates a UUID4 if
missing) and stashes it on ``request.state.request_id`` and the response
header so logs from upstream/downstream services line up.
"""

from __future__ import annotations

import uuid
from collections.abc import Awaitable, Callable

import structlog
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

HEADER_NAME = "X-Request-ID"


class RequestIdMiddleware(BaseHTTPMiddleware):
    """Ensure every request carries a stable ``X-Request-ID``."""

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        rid = request.headers.get(HEADER_NAME) or str(uuid.uuid4())
        request.state.request_id = rid

        # Bind for the duration of this request so structlog statements carry it.
        structlog.contextvars.bind_contextvars(request_id=rid)
        try:
            response = await call_next(request)
        finally:
            structlog.contextvars.unbind_contextvars("request_id")

        response.headers[HEADER_NAME] = rid
        return response
