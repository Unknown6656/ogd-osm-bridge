# Multi-stage build for osmpid-service.
#
# Stage 1 (builder): uses the official Astral `uv` image to build a wheel from
# the package source.
# Stage 2 (runtime): minimal python:3.12-slim, non-root user, runs the wheel.
#
# Build context expected to be the *package* directory:
#   docker build -t osmpid-service -f packages/osmpid-service/Dockerfile packages/osmpid-service

FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv
WORKDIR /app

COPY pyproject.toml uv.lock ./
COPY --from=core . /osmpid-core


RUN uv sync --frozen --no-dev

COPY . .

CMD uv run fastapi run src/osmpid_service/app.py --host 0.0.0 --port 8000