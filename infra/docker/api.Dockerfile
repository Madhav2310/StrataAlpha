# StrataAlpha API — FastAPI + Agent Orchestration

FROM python:3.11-slim AS base



WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \

    PYTHONUNBUFFERED=1 \

    PIP_NO_CACHE_DIR=1



# System dependencies

RUN apt-get update && apt-get install -y --no-install-recommends \

    build-essential \

    libpq-dev \

    curl \

    && rm -rf /var/lib/apt/lists/*



# Install Python dependencies

COPY pyproject.toml ./

RUN pip install --upgrade pip && \

    pip install -e ".[api]" 2>/dev/null || pip install -e . 2>/dev/null || true



# Copy application

COPY packages/ ./packages/

COPY apps/api/ ./apps/api/

COPY alembic.ini ./



EXPOSE 8000

ENV PORT=8000



CMD ["uvicorn", "apps.api.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]


