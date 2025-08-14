# Makefile for langextract-graph project

.PHONY: help install test test-unit test-integration lint format type-check security clean build docs serve-docs examples ci pre-commit

# Default target
help: ## Show this help message
	@echo "Available commands:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

# Development setup
install: ## Install the package and development dependencies
	uv sync --group dev
	uv pip install -e .

install-hooks: ## Install pre-commit hooks
	uv run pre-commit install
	uv run pre-commit install --hook-type commit-msg

# Testing
test: ## Run all tests
	uv run pytest -v

test-unit: ## Run unit tests only
	uv run pytest -m "not integration" -v

test-integration: ## Run integration tests only
	uv run pytest -m integration -v

test-fast: ## Run tests without external dependencies
	uv run pytest -m "not slow and not requires_dgraph and not requires_api_key" -v

test-coverage: ## Run tests with coverage report
	uv run pytest --cov=langextract_graph --cov-report=html --cov-report=term-missing

test-watch: ## Run tests in watch mode
	uv run pytest-watch

# Code quality
lint: ## Run all linting checks
	uv run black --check src/ tests/ examples/
	uv run isort --check-only src/ tests/ examples/
	uv run flake8 src/ tests/ examples/

format: ## Format code with black and isort
	uv run black src/ tests/ examples/
	uv run isort src/ tests/ examples/

type-check: ## Run type checking with mypy
	uv run mypy src/

security: ## Run security checks
	uv run bandit -r src/ -f json -o bandit-report.json
	uv run pip-audit

pre-commit: ## Run pre-commit on all files
	uv run pre-commit run --all-files

# Documentation
docs: ## Generate documentation (placeholder)
	@echo "Documentation generation not yet implemented"

serve-docs: ## Serve documentation locally (placeholder)
	@echo "Documentation serving not yet implemented"

# Examples
examples: ## Run example scripts
	uv run python examples/usage_example.py
	chmod +x examples/cli_examples.sh && ./examples/cli_examples.sh

# Building and publishing
build: ## Build the package
	uv build

clean: ## Clean build artifacts and caches
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info/
	rm -rf .coverage
	rm -rf htmlcov/
	rm -rf .pytest_cache/
	rm -rf .mypy_cache/
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete

# Docker operations (if using Docker)
docker-build: ## Build Docker image
	docker build -t langextract-graph .

docker-run: ## Run Docker container
	docker run --rm -it langextract-graph

# Database operations
dgraph-start: ## Start Dgraph using docker-compose
	cd examples && docker-compose up -d

dgraph-stop: ## Stop Dgraph
	cd examples && docker-compose down

dgraph-logs: ## View Dgraph logs
	cd examples && docker-compose logs -f

dgraph-health: ## Check Dgraph health
	curl -f http://localhost:8080/health || echo "Dgraph not responding"

# CI operations
ci: lint type-check test-coverage security ## Run all CI checks

ci-fast: lint type-check test-fast ## Run fast CI checks

# Development utilities
dev-setup: install install-hooks ## Complete development setup

dev-clean: clean ## Clean development environment
	rm -rf .venv/
	uv cache clean

dev-reset: dev-clean install ## Reset development environment

# Package management
deps-update: ## Update dependencies
	uv sync --upgrade

deps-audit: ## Audit dependencies for security issues
	uv run pip-audit

# Release preparation
release-check: clean build test-coverage lint type-check security ## Full release readiness check
	uv run twine check dist/*
	@echo "✅ Release check completed successfully"

# Utility targets
logs: ## View application logs (if any)
	@echo "No persistent logs configured"

status: ## Show project status
	@echo "Python version: $$(python --version)"
	@echo "UV version: $$(uv --version 2>/dev/null || echo 'UV not installed')"
	@echo "Package installed: $$(uv run python -c 'import langextract_graph; print(langextract_graph.__version__)' 2>/dev/null || echo 'Not installed')"
	@echo "Dgraph status: $$(curl -s http://localhost:8080/health >/dev/null && echo 'Running' || echo 'Not running')"

info: ## Show package information
	uv run python -c "
	import langextract_graph
	print(f'Package: {langextract_graph.__name__}')
	print(f'Version: {langextract_graph.__version__}')
	print(f'Location: {langextract_graph.__file__}')
	"

# Environment checks
check-env: ## Check environment setup
	@echo "Checking environment..."
	@python --version
	@uv --version 2>/dev/null || echo "❌ UV not installed"
	@echo "API Keys:"
	@echo "  GOOGLE_API_KEY: $$([ -n "$$GOOGLE_API_KEY" ] && echo "✅ Set" || echo "❌ Not set")"
	@echo "  OPENAI_API_KEY: $$([ -n "$$OPENAI_API_KEY" ] && echo "✅ Set" || echo "❌ Not set")"
	@echo "Dgraph: $$(curl -s http://localhost:8080/health >/dev/null && echo "✅ Running" || echo "❌ Not running")"

# Performance testing
perf-test: ## Run performance tests (placeholder)
	@echo "Performance testing not yet implemented"

benchmark: ## Run benchmarks (placeholder)
	@echo "Benchmarking not yet implemented"

# Maintenance
update-tools: ## Update development tools
	uv sync --upgrade
	uv run pre-commit autoupdate

migrate: ## Run any necessary migrations (placeholder)
	@echo "No migrations required"

# Quick commands
quick-test: test-fast ## Alias for fast tests

quick-check: format lint type-check ## Quick code quality check

all: clean install test-coverage lint type-check security build ## Run everything