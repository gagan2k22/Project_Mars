# ─────────────────────────────────────────────────────────────────────────────
# OPEX Manager — Backend Production Dockerfile
# Multi-stage build: keeps the final image lean and free of build tools.
# ─────────────────────────────────────────────────────────────────────────────

# ── Stage 1: dependency resolution ───────────────────────────────────────────
FROM python:3.11-slim AS builder

WORKDIR /build

# Install build dependencies for packages that need C extensions (bcrypt, psycopg2)
RUN apt-get update && apt-get install -y --no-install-recommends \
        gcc \
        libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt


# ── Stage 2: runtime image ───────────────────────────────────────────────────
FROM python:3.11-slim AS runtime

LABEL maintainer="Gagan Sharma" \
      version="3.0.0" \
      description="OPEX Manager backend API"

# Non-root user for security
RUN groupadd -r opex && useradd -r -g opex opex

WORKDIR /app

# Runtime system deps only
RUN apt-get update && apt-get install -y --no-install-recommends \
        libpq5 \
        curl \
    && rm -rf /var/lib/apt/lists/*

# Copy installed Python packages from builder
COPY --from=builder /install /usr/local

# Copy application source
COPY . .

# Create writable directories owned by the app user
RUN mkdir -p /app/backend/logs /app/backend/uploads /app/backend/data \
    && chown -R opex:opex /app

USER opex

# Environment defaults (override at runtime)
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    NODE_ENV=production \
    PORT=8000 \
    HOST=0.0.0.0

EXPOSE 8000

# Health check — depends on the /health endpoint in main.py
HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
    CMD curl -fsS http://localhost:8000/health || exit 1

CMD ["python", "-m", "uvicorn", "app.main:app", \
     "--host", "0.0.0.0", \
     "--port", "8000", \
     "--workers", "2", \
     "--loop", "uvloop", \
     "--log-level", "info"]
