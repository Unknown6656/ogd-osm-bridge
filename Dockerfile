FROM python:3.13-slim

WORKDIR /app

COPY core /core

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev

COPY ./backend .

EXPOSE 8000

#CMD ["sleep", "1000"]
 CMD ["uv", "run", "fastapi", "run", "--host", "0.0.0.0", "--port", "8000"]
# CMD ["uv", "run", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
