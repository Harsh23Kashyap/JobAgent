# Resume Matcher - Development Automation
# This Makefile provides convenient commands for development tasks

.PHONY: help install test test-unit test-integration test-functional test-all test-coverage clean lint format type-check security-scan dev-setup prod-setup

# Default target
help:
	@echo "Resume Matcher Development Commands:"
	@echo ""
	@echo "Setup Commands:"
	@echo "  make install          Install all dependencies"
	@echo "  make dev-setup        Setup development environment"
	@echo "  make prod-setup       Setup production environment"
	@echo ""
	@echo "Testing Commands:"
	@echo "  make test             Run all tests"
	@echo "  make test-unit        Run unit tests only"
	@echo "  make test-integration Run integration tests only"
	@echo "  make test-functional  Run functional tests only"
	@echo "  make test-coverage    Run tests with detailed coverage report"
	@echo "  make test-smoke       Run smoke tests only"
	@echo ""
	@echo "Code Quality Commands:"
	@echo "  make lint             Run code linting (flake8)"
	@echo "  make format           Format code (black + isort)"
	@echo "  make type-check       Run type checking (mypy)"
	@echo "  make security-scan    Run security scanning (bandit + safety)"
	@echo ""
	@echo "Development Commands:"
	@echo "  make clean            Clean up generated files"
	@echo "  make dev              Start development server"
	@echo "  make build            Build the application"
	@echo ""

# Installation and setup
install:
	pip install --upgrade pip
	pip install -r requirements.txt
	pip install -r requirements-test.txt

dev-setup: install
	@echo "Setting up development environment..."
	pre-commit install
	@echo "Development environment ready!"

prod-setup: install
	@echo "Setting up production environment..."
	@echo "Production environment ready!"

# Testing commands
test:
	python run_tests.py --all --verbose

test-unit:
	python run_tests.py --unit --verbose

test-integration:
	python run_tests.py --integration --verbose

test-functional:
	python run_tests.py --functional --verbose

test-smoke:
	python run_tests.py --smoke --verbose

test-coverage:
	python run_tests.py --all --verbose
	@echo "Opening coverage report..."
	open htmlcov/index.html 2>/dev/null || xdg-open htmlcov/index.html 2>/dev/null || echo "Coverage report available at htmlcov/index.html"

test-parallel:
	python run_tests.py --all --parallel --verbose

# Code quality
lint:
	flake8 src/ tests/ --max-line-length=100 --extend-ignore=E203,W503

format:
	black src/ tests/ --line-length=100
	isort src/ tests/ --profile black

type-check:
	mypy src/ --ignore-missing-imports --no-strict-optional

security-scan:
	bandit -r src/ -f json -o security-report.json || true
	bandit -r src/
	safety check --json --output safety-report.json || true
	safety check

# Development
clean:
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	rm -rf .coverage
	rm -rf htmlcov/
	rm -rf test_reports/
	rm -rf dist/
	rm -rf build/

dev:
	python api.py

build:
	@echo "Building Resume Matcher application..."
	python -m pytest tests/unit/ --quiet
	@echo "Build completed successfully!"

# CI/CD simulation
ci-test: lint type-check security-scan test
	@echo "All CI checks passed!"

# Database operations (if needed in future)
db-setup:
	@echo "Database setup would go here"

db-migrate:
	@echo "Database migration would go here"

# Docker operations (if needed in future)
docker-build:
	docker build -t resume-matcher .

docker-run:
	docker run -p 8000:8000 resume-matcher

# Utility commands
deps-check:
	python run_tests.py --check-deps

list-tests:
	python run_tests.py --list-tests

generate-report:
	python run_tests.py --report