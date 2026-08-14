# syntax=docker/dockerfile:1
FROM python:3.11-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN apt-get update && \
    apt-get install -y --no-install-recommends curl && \
    rm -rf /var/lib/apt/lists/*

RUN groupadd -g 10001 appgroup && \
    useradd -u 10001 -g appgroup -s /bin/bash -m appuser

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY simulator/ ./simulator/
COPY tests/ ./tests/

RUN mkdir -p /app/certs && chown -R appuser:appgroup /app

USER appuser

EXPOSE 8443 8080

HEALTHCHECK --interval=15s --timeout=5s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request, os; port = os.getenv('PORT', '8443'); ssl = os.getenv('SSL_ENABLED', 'false').lower() in ('true', '1'); scheme = 'https' if ssl else 'http'; import ssl as s; ctx = s._create_unverified_context() if ssl else None; urllib.request.urlopen(f'{scheme}://127.0.0.1:{port}/healthz', context=ctx, timeout=3)" || exit 1

CMD ["python", "-m", "simulator.start"]
