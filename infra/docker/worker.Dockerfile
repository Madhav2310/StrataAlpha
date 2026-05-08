# StrataAlpha Worker — Agent Orchestration & Workflow Execution

FROM python:3.11-slim AS base



WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \

    PYTHONUNBUFFERED=1 \

    PIP_NO_CACHE_DIR=1



RUN apt-get update && apt-get install -y --no-install-recommends \

    build-essential \

    libpq-dev \

    && rm -rf /var/lib/apt/lists/*



COPY pyproject.toml ./

RUN pip install --upgrade pip && \

    pip install -e ".[worker]" 2>/dev/null || pip install -e . 2>/dev/null || true



COPY packages/ ./packages/

COPY apps/worker/ ./apps/worker/



CMD ["python", "-m", "apps.worker.main"]


