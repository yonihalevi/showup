.PHONY: help dev env install lint test test-unit test-integration migrate db-up db-down

help:
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

install: ## Create venv and install all dependencies
	uv venv
	uv sync --all-extras

dev: ## Start dev server (requires db running)
	uv run uvicorn showup.api.app:create_app --factory --reload --host 0.0.0.0 --port 8000

env: ## Start docker services (db)
	docker compose up -d db
	docker compose up --wait db

env-test: ## Start test db
	docker compose up -d db_test
	docker compose up --wait db_test

env-down: ## Stop docker services
	docker compose down

migrate: ## Run Alembic migrations against dev DB
	uv run alembic upgrade head

migrate-test: ## Run Alembic migrations against test DB
	DATABASE_URL=postgresql+asyncpg://showup:showup@localhost:5433/showup_test uv run alembic upgrade head

lint: ## Run ruff linter
	uv run ruff check .
	uv run ruff format --check .

format: ## Auto-fix formatting
	uv run ruff check --fix .
	uv run ruff format .

test-unit: ## Run unit tests (no DB)
	uv run pytest tests/unit -v

test-integration: env-test migrate-test ## Run integration tests (requires docker)
	DATABASE_URL=postgresql+asyncpg://showup:showup@localhost:5433/showup_test uv run pytest tests/integration -v

test: test-unit test-integration ## Run all tests
