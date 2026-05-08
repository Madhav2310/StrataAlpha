.PHONY: install dev setup db migrate seed run-api run-worker run-ingestion run-web run-all test lint format clean



# =============================================================================

# SETUP

# =============================================================================

install:

	pip install -e ".[dev,ingestion]"



dev: install

	pre-commit install



setup: install db migrate seed

	@echo "StrataAlpha local environment ready."



# =============================================================================

# DATABASE

# =============================================================================

db:

	createdb strataalpha 2>/dev/null || true

	psql -d strataalpha -c "CREATE EXTENSION IF NOT EXISTS vector;" 2>/dev/null || true

	psql -d strataalpha -c "CREATE EXTENSION IF NOT EXISTS pg_trgm;" 2>/dev/null || true

	psql -d strataalpha -c "CREATE EXTENSION IF NOT EXISTS unaccent;" 2>/dev/null || true

	psql -d strataalpha -c "CREATE EXTENSION IF NOT EXISTS \"uuid-ossp\";" 2>/dev/null || true



migrate:

	alembic upgrade head



migrate-create:

	alembic revision --autogenerate -m "$(msg)"



seed:

	python scripts/seed_demo_data.py



# =============================================================================

# RUN SERVICES

# =============================================================================

run-api:

	uvicorn apps.api.app.main:app --host 0.0.0.0 --port 8100 --reload



run-worker:

	celery -A apps.worker.worker.main worker --loglevel=info --concurrency=4



run-ingestion:

	python -m apps.ingestion.ingestion.main



run-web:

	cd apps/web && npm run dev



run-all:

	@echo "Starting API (port 8100) and Web (port 3000)..."

	@make run-api & make run-web



# =============================================================================

# TESTING & QUALITY

# =============================================================================

test:

	pytest --cov=packages --cov=apps -v



test-fast:

	pytest -x --no-header -q



lint:

	ruff check .

	mypy packages/ apps/



format:

	ruff format .

	ruff check --fix .



# =============================================================================

# UTILITIES

# =============================================================================

clean:

	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true

	find . -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null || true

	find . -type d -name .mypy_cache -exec rm -rf {} + 2>/dev/null || true

	rm -rf dist/ build/ *.egg-info/



reembed:

	python scripts/reembed_chunks.py



backfill-sec:

	python scripts/backfill_sec.py



evals:

	python scripts/run_evals.py


