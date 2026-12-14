# Entry points for every reproducible step. Targets for phases that are not
# built yet exit with an error so that `make all` never pretends to succeed.

UV ?= uv
RUN := $(UV) run

.PHONY: setup data audit test lint format simulate revocable track-b track-c-scan track-c-triage track-c-artifacts track-c-inventory track-c-extract track-c-analyze experiments figures readme dashboard demo replicate replicate-quick paper archive talk all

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
	$(RUN) python scripts/simulate.py

revocable:  ## Evaluate the preregistered revocation extension on the same RNG streams
	$(RUN) python scripts/revocable_simulation.py

track-b:  ## Build the descriptive Track B verdict-tier audit
	$(RUN) python scripts/track_b_audit.py

track-c-scan:  ## Enumerate frozen logbook README files for outcome-blind Track C screening
	$(RUN) python scripts/track_c_scan.py --write $(ARGS)

track-c-triage:  ## Triage cached public README text for manual artifact review
	$(RUN) python scripts/track_c_readme_screen.py $(ARGS)

track-c-artifacts:  ## Fetch static README-linked artifacts for public triage candidates
	$(RUN) python scripts/track_c_artifact_probe.py

track-c-inventory:  ## Inventory schemas and hashes of fetched static artifacts
	$(RUN) python scripts/track_c_artifact_inventory.py

track-c-extract:  ## Verify and extract the candidate raw Track C sweep (no tests run)
	$(RUN) python scripts/track_c_extract.py

track-c-analyze:  ## Apply the approved exploratory transform and methods to Track C
	$(RUN) python scripts/track_c_analyze.py

experiments:  ## Run the real-data experiments into results/real/
	@echo "make experiments: blocked until the author labels the blind filter sample" >&2; exit 1

figures:  ## Build every figure in docs/figures/ from saved results
	$(RUN) python scripts/make_figures.py

readme:  ## Regenerate README.md from saved results
	$(RUN) python scripts/make_readme.py

dashboard:  ## Open the offline Textual dashboard
	$(RUN) vte dashboard

demo:  ## Show the guided saved-path demo
	$(RUN) vte demo

replicate:  ## Rebuild results in an isolated copy and compare outputs
	$(RUN) vte replicate

replicate-quick:  ## Run the quick isolated reproduction check
	$(RUN) vte replicate --quick

paper:  ## Generate paper numbers from results/ and compile the ICML draft
	$(RUN) python paper/generate_results.py
	TEXINPUTS=$(CURDIR)/paper/style/icml2027//: tectonic -X compile paper/main.tex

archive:  ## Build and check the anonymized source archive
	$(RUN) python scripts/build_anonymous_archive.py

talk:  ## Render offline HTML slides with toggleable speaker notes
	$(RUN) python scripts/render_talk.py

all: setup lint test data audit simulate revocable track-b experiments figures readme paper archive talk
