.PHONY: help install quality lint lint-fix test test-unit test-integration test-coverage ci pre-commit docker-build docker-run clean

.DEFAULT_GOAL := help

PYTHON := python3
APP_PATH := app/
TEST_PATH := tests/
MIN_COVERAGE := 70

help: ## Show this help message
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

install: ## Install dependencies
	$(PYTHON) -m pip install -r requirements.txt

# =============================================================================
# TESTING COMMANDS
# =============================================================================

test: ## Run all tests
	ENV=test $(PYTHON) -m pytest $(TEST_PATH) -v --tb=short

test-unit: ## Run unit tests only
	ENV=test $(PYTHON) -m pytest $(TEST_PATH) -v --tb=short -m "not integration"

test-integration: ## Run integration tests only
	ENV=test $(PYTHON) -m pytest $(TEST_PATH) -v --tb=short -m "integration"

test-coverage: ## Run tests with coverage report
	ENV=test $(PYTHON) -m pytest $(TEST_PATH) \
		--cov=$(APP_PATH) \
		--cov-report=term-missing \
		--cov-report=html:coverage_html \
		--cov-report=xml:coverage.xml \
		--cov-fail-under=$(MIN_COVERAGE) \
		-v --tb=short

test-ci: ## Run tests for CI/CD (with JUnit XML and coverage)
	ENV=test $(PYTHON) -m pytest $(TEST_PATH) \
		--cov=$(APP_PATH) \
		--cov-report=term-missing \
		--cov-report=xml:coverage.xml \
		--cov-fail-under=$(MIN_COVERAGE) \
		--junitxml=test-results.xml \
		-v --tb=short

test-fast: ## Run quick smoke tests
	ENV=test $(PYTHON) -m pytest $(TEST_PATH) -v --tb=short -m "smoke" -x

# CODE QUALITY (Using the Framework)
quality:
	$(PYTHON) scripts/quality_check.py check --path $(APP_PATH) --verbose

lint:
	$(PYTHON) scripts/quality_check.py check --path $(APP_PATH)

lint-fix:
	$(PYTHON) -m isort --profile=black --line-length=120 $(APP_PATH)

report-html:
	$(PYTHON) scripts/quality_check.py report --path $(APP_PATH) --format html --output quality-report.html

report-json:
	$(PYTHON) scripts/quality_check.py report --path $(APP_PATH) --format json --output quality-report.json

# INDIVIDUAL TOOLS

flake8:
	$(PYTHON) -m flake8 --config=.flake8 $(APP_PATH)

pylint:
	$(PYTHON) -m pylint --rcfile=pyproject.toml $(APP_PATH)

isort:
	$(PYTHON) -m isort --check-only --diff --profile=black --line-length=120 $(APP_PATH)
pydocstyle:
	$(PYTHON) -m pydocstyle --convention=google --add-ignore=D100,D104,D107,D203,D213 $(APP_PATH)

pyflakes:
	$(PYTHON) -m pyflakes $(APP_PATH)

pycodestyle:
	$(PYTHON) -m pycodestyle --max-line-length=120 --ignore=E501,W503,W504,E203 $(APP_PATH)

# CI/CD & PRE-COMMIT

ci:
	$(PYTHON) scripts/quality_check.py check --ci --min-score 70 --path $(APP_PATH)

pre-commit-install:
	$(PYTHON) scripts/quality_check.py install-hooks

pre-commit:
	pre-commit run --all-files

generate-ci-github:
	$(PYTHON) scripts/quality_check.py generate-ci --platform github

generate-ci-gitlab:
	$(PYTHON) scripts/quality_check.py generate-ci --platform gitlab

generate-ci-bitbucket:
	$(PYTHON) scripts/quality_check.py generate-ci --platform bitbucket

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	rm -f quality-report.html quality-report.json .coverage 2>/dev/null || true
