# Entry points for every reproducible step. Targets for phases that are not
# built yet exit with an error so that `make all` never pretends to succeed.

UV ?= uv
RUN := $(UV) run

.PHONY: setup data audit test lint format simulate experiments figures readme all

setup:  ## Create the virtual environment from uv.lock
	$(UV) sync --locked

data:  ## Fetch the pinned reproduction verdict data into data/raw/
	$(RUN) python scripts/download_data.py

audit:  ## Audit the verdict data into results/data_audit.json
	$(RUN) python scripts/data_audit.py

test:  ## Run the unit tests
	$(RUN) pytest

lint:  ## Lint, format check, and type check
	$(RUN) ruff check .
	$(RUN) ruff format --check .
	$(RUN) mypy

format:  ## Apply ruff fixes and formatting
	$(RUN) ruff check --fix .
	$(RUN) ruff format .

simulate:  ## Run the synthetic simulations into results/sim/
	@echo "make simulate: not implemented yet (Phase 2, core library)" >&2; exit 1

experiments:  ## Run the real-data experiments into results/real/
	@echo "make experiments: not implemented yet (Phase 3, real-data experiments)" >&2; exit 1

figures:  ## Build every figure in docs/figures/ from saved results
	@echo "make figures: not implemented yet (Phase 4, figures)" >&2; exit 1

readme:  ## Regenerate README.md from saved results
	@echo "make readme: not implemented yet (Phase 4, README)" >&2; exit 1

all: setup lint test data audit simulate experiments figures readme
