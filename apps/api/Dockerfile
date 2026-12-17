# Multi-stage production Dockerfile for RaceMind API
FROM python:3.13-slim as builder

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

RUN pip install --upgrade pip setuptools wheel
RUN pip install -e /app/packages/config
RUN pip install -e /app/packages/schemas
RUN pip install -e /app/apps/api

# Final runtime image
FROM python:3.13-slim as runner

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

RUN apt-get update && apt-get install -y --no-install-recommends \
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

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD curl -f http://localhost:8000/api/v1/health || exit 1

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
