FROM ghcr.io/astral-sh/uv:python3.14-bookworm-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONPATH=/app/src \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

# Install locked runtime dependencies first so source edits keep the cache.
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project \
    && uv pip install --python /app/.venv/bin/python "websockets>=15"

COPY backend/src ./src

EXPOSE 8000

CMD ["sh", "-c", "alembic -c src/adapters/database/alembic.ini upgrade head && exec uvicorn adapters.api.main:app --host 0.0.0.0 --port 8000"]
