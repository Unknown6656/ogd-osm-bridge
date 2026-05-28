# Multi-stage build for osmpid-service.
#
# Stage 1 (builder): uses the official Astral `uv` image to build a wheel from
# the package source.
# Stage 2 (runtime): minimal python:3.12-slim, non-root user, runs the wheel.
#
# Build context expected to be the *package* directory:
#   docker build -t osmpid-service -f packages/osmpid-service/Dockerfile packages/osmpid-service

FROM python:3.12-slim AS builder
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv
WORKDIR /build
COPY pyproject.toml ./
COPY README.md ./
COPY src ./src
RUN uv build --wheel

FROM python:3.12-slim AS runtime
RUN useradd -m -u 1000 app \
 && pip install --no-cache-dir uv
COPY --from=builder /build/dist/*.whl /tmp/
RUN pip install --no-cache-dir /tmp/*.whl \
 && rm /tmp/*.whl
USER app
EXPOSE 8000
ENV OSMPID_HOST=0.0.0.0 \
    OSMPID_PORT=8000 \
    PYTHONUNBUFFERED=1
CMD ["osmpid-service"]
