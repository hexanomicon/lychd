SHELL := /bin/bash

.DEFAULT_GOAL := help

# Export Make variables to recipes and hide recursive directory messages.
.EXPORT_ALL_VARIABLES:
MAKEFLAGS += --no-print-directory

# @ hides the recipe itself and keeps the command's output visible.
# Help groups use ##@. Target descriptions and standalone examples use ##.
.PHONY: help
help: ## Display the available targets
	@awk 'BEGIN {FS = ":.*## "; width = 15; printf "\nUsage:\n  make \033[36m<target>\033[0m\n"} \
	    /^[a-zA-Z0-9_-]+:.*## / { \
	        if (has_details) print ""; \
	        printf "  \033[36m%-*s\033[0m %s\n", width, $$1, $$2; \
	        has_details = 0; \
	    } \
	    /^##@ / { \
	        printf "\n\033[1m%s\033[0m\n", substr($$0, 5); \
	        has_details = 0; \
	    } \
	    /^## / { \
	        detail = substr($$0, 4); \
	        if (detail ~ /^make /) detail = "$$ " detail; \
	        printf "%*s%s\n", width + 5, "", detail; \
	        has_details = 1; \
	    }' $(MAKEFILE_LIST)

# =============================================================================
##@ Developer Utils
# =============================================================================

.PHONY: uv
uv: ## Install uv on Linux or macOS
	@set -o pipefail; curl -fsSL https://astral.sh/uv/install.sh | sh

.PHONY: deps
deps: ## Sync development and server dependencies (optional GROUP)
	@if [[ -n "$${GROUP:-}" ]]; then \
	    uv sync --locked --only-group "$$GROUP"; \
	else \
	    uv sync --locked --extra server; \
	fi
	@if [[ -z "$${GROUP:-}" && -f src/clients/web/package.json ]]; then \
	    cd src/clients/web && npm ci; \
	fi
## make deps GROUP=docs
## make deps GROUP=dev

.PHONY: clean
clean: docs-clean ## Remove generated files, caches and web dependencies
	@rm -rf -- build dist .pytest_cache .ruff_cache .coverage .coverage.* htmlcov \
	    node_modules src/clients/web/node_modules src/clients/web/.svelte-kit src/clients/web/build src/clients/web/dist \
	    src/clients/web/openapi.json && \
	    find src/backend -type d \( -name __pycache__ -o -name '*.egg-info' \) -prune -exec rm -rf -- {} +

.PHONY: destroy
destroy: ## Remove the local Python virtual environment (.venv)
	@rm -rf -- .venv

# =============================================================================
##@ Tests and Linting
# =============================================================================

# Ruff applies safe fixes before formatting. TARGET replaces the default paths.
.PHONY: ruff
ruff: ## Fix and format Python code, optionally under TARGET
	@set -- src/backend e2e; \
	if [[ -n "$${TARGET:-}" ]]; then set -- "$$TARGET"; fi; \
	uv run --locked ruff check --fix -- "$$@" && uv run --locked ruff format -- "$$@"

# BasedPyright lives in the typing group. An empty TARGET uses pyproject.toml paths.
.PHONY: pyright
pyright: ## Run BasedPyright, optionally under TARGET
	@uv run --locked --extra server --group typing basedpyright $${TARGET:+"$$TARGET"}

.PHONY: type-check
type-check: pyright ## Run type checking, optionally under TARGET

.PHONY: codespell
codespell: ## Check spelling in source and docs, optionally under TARGET
	@set -- src/backend e2e docs README.md; \
	if [[ -n "$${TARGET:-}" ]]; then set -- "$$TARGET"; fi; \
	uv run --locked codespell -- "$$@"

.PHONY: lint
lint: ruff ## Fix and format with Ruff, then check types and spelling
	@$(MAKE) type-check
	@$(MAKE) codespell
## TARGET limits lint to one file or directory.
## make lint TARGET=src/backend/lychd/cli

# TARGET selects a path, K filters by name, and N sets the xdist worker count.
# Make turns $$ into $ for Bash. ${K:-} gives pytest an empty filter when K is unset.
.PHONY: test
test: ## Run backend tests or select them with TARGET, K and N
	@uv run --locked --extra server pytest -k "$${K:-}" -n "$${N:-0}" -- $${TARGET:+"$$TARGET"}
## TARGET selects a file, directory or test ID.
## K filters by name. N sets the worker count (default 0).
## make test K=animation
## make test TARGET=src/backend/tests/unit N=4

.PHONY: test-worker
test-worker: ## Run the worker end-to-end test in a disposable PostgreSQL container
	@uv run --locked --no-dev --group test --group container-test --extra server pytest e2e/test_worker.py

.PHONY: coverage
coverage: ## Measure branch coverage across the full Python package
	@uv run --locked --extra server pytest --cov -- $${TARGET:+"$$TARGET"}

.PHONY: types
types: ## Generate Altar's TypeScript contract from the Vessel API
	@set -euo pipefail; \
	    codex=$$(mktemp -d); \
	    trap 'rm -rf -- "$$codex"' EXIT; \
	    printf '%s\n' '[server.database]' 'host = "127.0.0.1"' > "$$codex/lychd.toml"; \
	    printf '%s\n' 'from pathlib import Path' 'from lychd.app import create_app' \
	        'def app():' '    return create_app(codex=Path(__file__).parent)' > "$$codex/lychd_schema_app.py"; \
	    PYTHONPATH="$$codex" uv run --locked --extra server litestar --app lychd_schema_app:app schema openapi --output src/clients/web/openapi.json
	@npm --prefix src/clients/web run generate

# =============================================================================
##@ Docs
# =============================================================================
#Default  port
PORT ?= 7778

.PHONY: docs-clean
docs-clean: ## Remove the generated documentation site
	@rm -rf -- site

.PHONY: docs
docs: docs-clean ## Build and serve at 127.0.0.1:7778 (override with PORT=8080)
	@uv run --locked --group docs zensical serve --dev-addr "127.0.0.1:$$PORT"

.PHONY: docs-build
docs-build: docs-clean ## Build the documentation site and fail on warnings
	@uv run --locked --group docs zensical build --strict
