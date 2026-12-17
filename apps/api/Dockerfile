# Multi-stage production Dockerfile for RaceMind API
FROM python:3.13-slim AS builder

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY apps/api/pyproject.toml /app/apps/api/
COPY packages /app/packages/

RUN pip install --no-cache-dir --upgrade "pip>=26.3" "setuptools>=84.1.0" wheel \
    && pip install --no-cache-dir -e /app/packages/config \
    && pip install --no-cache-dir -e /app/packages/schemas \
    && pip install --no-cache-dir -e /app/apps/api

# Final runtime image
FROM python:3.13-slim AS runner

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    PYTHONPATH="/app/apps/api"

RUN apt-get update && apt-get upgrade -y --no-install-recommends && apt-get install -y --no-install-recommends \
    libpq5 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Run as non-root user for security
RUN groupadd -r racemind && useradd -r -g racemind -d /app -s /sbin/nologin racemind

COPY --from=builder /opt/venv /opt/venv
COPY apps/api /app/apps/api
COPY packages /app/packages

RUN chown -R racemind:racemind /app
USER racemind

WORKDIR /app/apps/api

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=3 \
  CMD sh -c 'curl -f http://127.0.0.1:${PORT:-8000}/api/v1/ready || exit 1'

CMD ["sh", "-c", "alembic upgrade head && exec uvicorn src.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]
