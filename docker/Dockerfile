FROM python:3.11-slim AS builder

WORKDIR /build

# System deps for asyncpg compilation
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --upgrade pip \
    && pip install --prefix=/install --no-cache-dir -r requirements.txt

FROM python:3.11-slim AS runtime

LABEL maintainer="your@email.com"
LABEL description="Telegram Crypto Trading Signal Bot"

# Non-root user for security
RUN useradd --create-home --shell /bin/bash botuser

WORKDIR /app

# Copy installed packages from builder
COPY --from=builder /install /usr/local

# Copy application source
COPY --chown=botuser:botuser . .

# Create logs directory
RUN mkdir -p /app/logs && chown botuser:botuser /app/logs

USER botuser

# FastAPI port
EXPOSE 8000

# Healthcheck via FastAPI endpoint
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

CMD ["python", "main.py"]
