# LLM-Based Utility Load Forecasting System
# Multi-stage Dockerfile optimized for ARM64 (Apple Silicon) and AMD64
# 
# CONSTRAINT: Container must build on arm64 (per challenge requirements)
# This Dockerfile uses multi-arch base images that support both ARM64 and AMD64
# When building on ARM64, Docker will automatically use ARM64 images

# =============================================================================
# Stage 1: Builder - Install dependencies
# =============================================================================
# python:3.11-slim is a multi-arch image that supports ARM64 natively
FROM python:3.11-slim as builder

WORKDIR /build

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Install dependencies to a virtual environment
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# =============================================================================
# Stage 2: Runtime - Final image
# =============================================================================
# Runtime stage uses the same multi-arch base image for ARM64 compatibility
FROM python:3.11-slim as runtime

# Metadata
LABEL maintainer="Nexus Assessment"
LABEL description="LLM-Based Utility Load Forecasting with DeepSeek R1"
LABEL version="1.0"

# Create non-root user for security
RUN groupadd --gid 1000 forecast && \
    useradd --uid 1000 --gid forecast --shell /bin/bash --create-home forecast

WORKDIR /app

# Copy virtual environment from builder
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy application code
COPY --chown=forecast:forecast src/ ./src/
COPY --chown=forecast:forecast main.py .
COPY --chown=forecast:forecast docker_entrypoint.py .
COPY --chown=forecast:forecast data/ ./data/

# Create outputs directory
RUN mkdir -p /app/outputs/plots && chown -R forecast:forecast /app/outputs

# Switch to non-root user
USER forecast

# Environment variables (overridable at runtime)
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app \
    LOG_LEVEL=INFO \
    DATA_DIR=/app/data \
    OUTPUT_DIR=/app/outputs

# Health check
HEALTHCHECK --interval=60s --timeout=30s --start-period=10s --retries=3 \
    CMD python -c "import src; print('OK')" || exit 1

# Default entrypoint - Docker-friendly output format
ENTRYPOINT ["python", "docker_entrypoint.py"]

# Default arguments (can be overridden)
# --windows: Number of validation windows per utility
# --forecast-only: Skip validation, only generate forecasts (faster)
CMD ["--windows", "3"]
