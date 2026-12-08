# Nómos — the everyday commands, from the repo root.  `make` lists them.
#
# Everything that runs a model goes through the worker (ADR 0004): these targets
# submit jobs with `nomergon submit` inside the worker container, so each run is
# an ops.jobs row with its log, visible in the UI's Jobs page.

COUNTRY ?= FR
YEAR    ?= 2025
MODEL   ?=
LIMIT   ?=
FORCE   ?=

# The container engine: Podman when it is installed (docs/podman.md), else Docker
# (docs/docker.md). Force one with ENGINE=podman / ENGINE=docker.
ENGINE  ?= $(if $(shell command -v podman 2>/dev/null),podman,docker)
# Podman goes through podman-compose (it maps `devices: nvidia.com/gpu=all` to CDI)
# and starts the GPU worker as the CDI service; Docker uses its device reservation.
ifeq ($(ENGINE),podman)
COMPOSE     ?= podman-compose
GPU_PROFILE ?= gpu-cdi
else
COMPOSE     ?= docker compose
GPU_PROFILE ?= gpu
endif

# The running worker container: the GPU one, else the CPU one.
WORKER = $(shell $(ENGINE) ps --format '{{.Names}}' | grep -xE 'nomergon-worker(-cpu|-cdi|-direct)?' | head -n1)
# The worker's CLIs (nomergon, nomoscope-workflow, nomokrisis-eval) live in its venv.
BIN = /app/.venv/bin
# Software OpenGL for the Tauri apps under WSL.
TAURI_ENV = $(if $(shell grep -qi microsoft /proc/version 2>/dev/null && echo wsl),LIBGL_ALWAYS_SOFTWARE=1)

.DEFAULT_GOAL := help
.PHONY: help up-gpu up-cpu up-gpu-direct up down logs status jobs init-db upgrade _db-ready worker-restart worker-update \
        update ui rag-ui mcp embed translate batch stop-batch _worker \
        sync test test-python test-apps db-init migrate lint fmt rust-fmt rust-clippy

help: ## List the targets
	@grep -hE '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-10s %s\n", $$1, $$2}'
	@echo ""
	@echo "  Engine: $(ENGINE) ($(COMPOSE))"
	@echo "  Database for db-init/migrate: $(DB) (from .env; DB=local or DB=remote to force)"
	@echo "  Variables: COUNTRY=$(COUNTRY) YEAR=$(YEAR) MODEL=<from the worker's list> LIMIT=<n> FORCE=1"

# --------------------------------------------------------------------- stack --

# The worker mounts .env read-only (it re-reads it for every job): the file must exist.
.env:
	cp .env.example .env && chmod 600 .env
	@echo "created .env from .env.example: fill it in"

up-gpu: .env ## Start Postgres, pgAdmin, Phoenix and the worker on the NVIDIA GPU
	$(COMPOSE) --profile $(GPU_PROFILE) up -d --build
	@$(MAKE) --no-print-directory upgrade

up-cpu: .env ## Same, with the worker on the CPU (no NVIDIA runtime needed)
	$(COMPOSE) --profile cpu up -d --build
	@$(MAKE) --no-print-directory upgrade

# No NVIDIA Container Toolkit and no admin to install it: the worker-direct service gets
# the GPU devices and the host's driver libraries by hand (docker-compose.yml).
up-gpu-direct: .env ## The GPU worker without the NVIDIA Container Toolkit (run `make down` first)
	$(COMPOSE) --profile gpu-direct up -d --build
	@$(MAKE) --no-print-directory upgrade

up: ## Start only Postgres, pgAdmin and Phoenix (no worker)
	$(COMPOSE) up -d
	@$(MAKE) --no-print-directory upgrade

# The compose service and profile of the running worker container
# (nomergon-worker-direct -> worker-direct, profile gpu-direct).
WORKER_SERVICE = $(patsubst nomergon-%,%,$(WORKER))
WORKER_PROFILE = $(if $(filter worker,$(WORKER_SERVICE)),gpu,$(if $(filter worker-cpu,$(WORKER_SERVICE)),cpu,gpu-$(patsubst worker-%,%,$(WORKER_SERVICE))))

# A new key or model in .env needs neither of these: the worker follows the file. They are
# for a setting of the worker process itself (WORKER_CONCURRENCY, a database URL) and code.
worker-restart: _worker ## Recreate the worker alone (the stack keeps running; jobs in flight stop)
	$(COMPOSE) --profile $(WORKER_PROFILE) up -d --no-deps --force-recreate $(WORKER_SERVICE)

worker-update: _worker ## Rebuild the worker image after a code change (about a minute) and recreate it
	@$(MAKE) --no-print-directory upgrade
	$(COMPOSE) --profile $(WORKER_PROFILE) build $(WORKER_SERVICE)
	$(COMPOSE) --profile $(WORKER_PROFILE) up -d --no-deps --force-recreate $(WORKER_SERVICE)

down: ## Stop the stack (keeps the data; never use `down -v` without a backup)
	$(COMPOSE) --profile gpu --profile gpu-cdi --profile gpu-direct --profile cpu down

logs: _worker ## Follow the worker's log
	$(ENGINE) logs -f $(WORKER)

status: _worker ## Workers and the models they publish
	$(ENGINE) exec $(WORKER) $(BIN)/nomergon status
	@# The worker re-reads its mounted .env; a tool that replaced the file left it on the old copy.
	@if [ "$$(sha256sum < .env)" = "$$($(ENGINE) exec $(WORKER) sh -c 'sha256sum < /app/.env')" ]; then \
	  echo ".env: the worker sees the current file"; \
	else \
	  echo ".env: the worker sees an older copy (the file was replaced, not edited in place): make worker-restart"; \
	fi

jobs: _worker ## The latest jobs
	$(ENGINE) exec $(WORKER) $(BIN)/nomergon jobs

init-db: upgrade ## Create the params and eval schemas (the same as `make upgrade`)

# ------------------------------------------------------------------ workflow --

update: _worker ## Agentic update of every parameter of COUNTRY for system year YEAR
	$(ENGINE) exec $(WORKER) $(BIN)/nomergon submit workflow --wait \
	  country=$(COUNTRY) year=$(YEAR) \
	  $(if $(MODEL),model=$(MODEL)) $(if $(LIMIT),limit=$(LIMIT)) $(if $(FORCE),force=true)

# ----------------------------------------------------------------------- UIs --

# The apps build against WebKitGTK's development libraries. A host without them (and no
# admin to install them) builds and runs the app in a container that has them instead:
# Nomoscope-agentic-workflow/tauri-box.sh. TAURI_BOX=box / TAURI_BOX= forces either way.
TAURI_BOX ?= $(if $(shell pkg-config --exists webkit2gtk-4.1 2>/dev/null && echo host),,box)

ui: ## Run the validation UI (desktop app; upgrades the database first)
	@$(MAKE) --no-print-directory upgrade || echo "warning: the database could not be upgraded (is the stack up?); the app will say what is missing" >&2
ifeq ($(TAURI_BOX),box)
	ENGINE=$(ENGINE) Nomoscope-agentic-workflow/tauri-box.sh ui
else
	cd Nomoscope-agentic-workflow/ui && { [ -d node_modules ] || npm install; } && $(TAURI_ENV) npm run tauri dev
endif

rag-ui: ## Run the RAG chat (desktop app; upgrades the database first)
	@$(MAKE) --no-print-directory upgrade || echo "warning: the database could not be upgraded (is the stack up?); the app will say what is missing" >&2
ifeq ($(TAURI_BOX),box)
	ENGINE=$(ENGINE) Nomoscope-agentic-workflow/tauri-box.sh rag-ui
else
	cd Nomoscope-agentic-workflow/rag-ui && { [ -d node_modules ] || npm install; } && $(TAURI_ENV) npm run tauri dev
endif

MCP_HOST ?= 127.0.0.1
MCP_PORT ?= 8765
mcp: ## Run the MCP server over HTTP (MCP_HOST= MCP_PORT=; each request carries the analyst's own login)
	@$(MAKE) --no-print-directory upgrade || echo "warning: the database could not be upgraded (is the stack up?)" >&2
	cd mcp-server && uv run nomos-mcp --http --host $(MCP_HOST) --port $(MCP_PORT)

# ------------------------------------------------------------------- batches --

embed: _worker ## Embed every chunk that has no vector yet
	$(ENGINE) exec $(WORKER) $(BIN)/nomergon submit embed --wait

# The model defaults to EUROMOD_TRANSLATE_MODEL, else WORKFLOW_MODEL, from .env.
translate: _worker ## Translate non-English texts to English (MODEL= to override)
	$(ENGINE) exec -e MODEL_ARG=$(MODEL) $(WORKER) sh -c '$(BIN)/nomergon submit translate --wait \
	  model="$${MODEL_ARG:-$${EUROMOD_TRANSLATE_MODEL:-$$WORKFLOW_MODEL}}" target_lang=en'

batch: translate embed ## The nightly batch: translate, then embed (originals and translations)

# Safe in a cron entry: committed translations and vectors are kept, the next
# batch resumes where this one stopped, and no batch running is not an error.
stop-batch: _worker ## Stop the nightly batch: cancel queued/running translate and embed jobs
	$(ENGINE) exec $(WORKER) $(BIN)/nomergon cancel --type translate --type translate-params --type embed

# ---------------------------------------------------------------- migrations --
# Apply, in order, each Nomotheca-RAG/db/migrations/*.sql the database has not
# recorded in schema_migrations, and record it. Fresh databases (schema.sql)
# start with every migration recorded.

#
# Which database `migrate` and `db-init` act on. local: the db container. remote: the
# server in .env's WORKFLOW_DATABASE_URL (JRC PostgreSQL DEV), reached with psql from a
# throwaway container, so the host needs no psql; the URL travels in the environment,
# never on a command line. The default follows .env: remote unless the URL is localhost.
DB ?= $(shell grep -sE '^WORKFLOW_DATABASE_URL=' .env | grep -qvE '@(localhost|127\.0\.0\.1)[:/]' && echo remote || echo local)
DB_CONTAINER ?= nomotheca-legislation-db
PG_IMAGE     ?= docker.io/pgvector/pgvector:pg17
ifeq ($(DB),remote)
PSQL = WORKFLOW_DATABASE_URL="$$(sed -n 's/^WORKFLOW_DATABASE_URL=//p' .env | tail -n1)" \
       $(ENGINE) run --rm -i -e WORKFLOW_DATABASE_URL $(PG_IMAGE) \
       sh -c 'exec psql "$$WORKFLOW_DATABASE_URL" -v ON_ERROR_STOP=1 -q "$$@"' psql
else
PSQL = $(ENGINE) exec -i $(DB_CONTAINER) psql -U jrc -d legislation -v ON_ERROR_STOP=1 -q
endif

# The local container applies schema.sql, seed.sql and ops_schema.sql on its first start;
# a remote database gets them here, once, in one transaction (schema.sql is not re-runnable).
# The DEV logins own their database but are not superusers: the four trusted extensions
# they create themselves, `vector` a DBA must create first.
db-init: ## Create the schema in an empty remote database (then `make init-db`)
	@if [ -n "$$($(PSQL) -Atc "SELECT to_regclass('public.schema_migrations')")" ]; then \
	  echo "This database already has the schema: use 'make migrate'." >&2; exit 1; fi
	@if [ -z "$$($(PSQL) -Atc "SELECT 1 FROM pg_extension WHERE extname = 'vector'")" ]; then \
	  echo "The vector extension is missing and only a superuser can create it. Ask the DBA to run," >&2; \
	  echo "in this database:   CREATE EXTENSION vector;" >&2; exit 1; fi
	cat Nomotheca-RAG/db/schema.sql Nomotheca-RAG/db/seed.sql Nomergon-worker/db/ops_schema.sql \
	  | $(PSQL) --single-transaction
	@echo "Schema created. Next: start the worker (make up-cpu), then make init-db."

migrate: ## Apply the legislation-DB migrations this database has not recorded
	@$(PSQL) -c "SET client_min_messages = warning; CREATE TABLE IF NOT EXISTS schema_migrations (name text PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now())"
	@applied=$$($(PSQL) -Atc "SELECT name FROM schema_migrations") || exit 1; \
	for f in Nomotheca-RAG/db/migrations/*.sql; do \
	  name=$$(basename $$f .sql); \
	  if ! printf '%s\n' "$$applied" | grep -qxF "$$name"; then echo "applying $$name"; \
	    { $(PSQL) < $$f && $(PSQL) -c "INSERT INTO schema_migrations (name) VALUES ('$$name') ON CONFLICT DO NOTHING"; } || exit 1; \
	  fi; \
	done; echo "migrations up to date"

# The ops, params and eval schemas are whole files, re-applied (each is idempotent) when
# their content differs from what the database last had: public.schema_files holds each
# file's sha256 (nomoscope_workflow/schema_files.py records it too, from the init-db
# commands). In dependency order. The review UI compares the same hashes at startup.
SCHEMA_FILES = Nomergon-worker/db/ops_schema.sql \
               Nomoscope-agentic-workflow/pipeline/db/params_schema.sql \
               Nomokrisis-evaluation_pipeline/db/eval_schema.sql

# Wait for the local server to accept TCP connections: on a fresh volume's first start the
# entrypoint runs its init scripts on a socket-only server, which must not be upgraded.
_db-ready:
ifeq ($(DB),local)
	@for i in $$(seq 60); do \
	  $(ENGINE) exec $(DB_CONTAINER) pg_isready -q -h 127.0.0.1 -U jrc -d legislation 2>/dev/null && exit 0; sleep 1; \
	done; echo "the database container $(DB_CONTAINER) is not ready" >&2; exit 1
endif

upgrade: _db-ready migrate ## Bring the database up to this checkout (migrations, ops/params/eval schemas)
	@$(PSQL) -c "SET client_min_messages = warning; CREATE TABLE IF NOT EXISTS schema_files (file text PRIMARY KEY, sha256 text NOT NULL, applied_at timestamptz NOT NULL DEFAULT now()); GRANT SELECT ON schema_files TO PUBLIC"
	@for f in $(SCHEMA_FILES); do \
	  sum=$$(sha256sum < $$f | cut -c1-64); \
	  have=$$($(PSQL) -Atc "SELECT sha256 FROM schema_files WHERE file = '$$f'") || exit 1; \
	  if [ "$$sum" != "$$have" ]; then echo "applying $$f"; \
	    { echo "SET client_min_messages = warning;"; cat $$f; printf "\nINSERT INTO schema_files (file, sha256) VALUES ('%s', '%s') ON CONFLICT (file) DO UPDATE SET sha256 = EXCLUDED.sha256, applied_at = now();\n" "$$f" "$$sum"; } \
	      | $(PSQL) --single-transaction || exit 1; \
	  fi; \
	done; echo "schemas up to date"

# --------------------------------------------------------------------- tests --
# Every suite, on the host. Python runs on the one workspace lock (root
# uv.lock); suites needing the stack skip their live tests when it is down.

PY_PACKAGES = nomos-llm Nomotheca-RAG/ingest Nomoscope-agentic-workflow/pipeline \
              Nomokrisis-evaluation_pipeline Nomergon-worker mcp-server

sync: ## Install every Python package into the workspace .venv (one lock)
	uv sync --all-packages --extra embeddings

# ---------------------------------------------------------------------- lint --
# The same checks as .pre-commit-config.yaml (`uvx pre-commit install` once).
# JS tools come from the root package.json: `npm ci` at the repo root first.

RUFF        = uvx ruff@0.15.0
TAURI_CRATES = Nomoscope-agentic-workflow/ui/src-tauri Nomoscope-agentic-workflow/rag-ui/src-tauri

lint: ## Check Python (ruff), JS/Svelte (ESLint, Prettier), Rust (rustfmt, clippy)
	$(RUFF) check .
	$(RUFF) format --check .
	npm run -s lint
	@for c in $(TAURI_CRATES); do (cd $$c && cargo fmt --check) || exit 1; done
	$(MAKE) --no-print-directory rust-clippy

fmt: ## Apply every formatter and safe auto-fix (ruff, Prettier, ESLint, rustfmt)
	$(RUFF) check --fix .
	$(RUFF) format .
	npm run -s fmt
	$(MAKE) --no-print-directory rust-fmt

rust-fmt:
	@for c in $(TAURI_CRATES); do (cd $$c && cargo fmt) || exit 1; done

rust-clippy:
	@for c in $(TAURI_CRATES); do (cd $$c && cargo clippy --all-targets --quiet -- -D warnings) || exit 1; done

test: test-python test-apps ## Run every test suite (Python packages, both Tauri apps)

test-python:
	@set -e; for p in $(PY_PACKAGES); do echo "== $$p"; (cd "$$p" && uv run --frozen pytest -q); done

test-apps:
	cd Nomoscope-agentic-workflow/ui && npm test
	cd Nomoscope-agentic-workflow/rag-ui && npm test
	cd Nomoscope-agentic-workflow/ui/src-tauri && cargo test
	cd Nomoscope-agentic-workflow/rag-ui/src-tauri && cargo test

_worker:
	@if [ -z "$(WORKER)" ]; then \
	  echo "No worker running: start it with 'make up-gpu' or 'make up-cpu'." >&2; exit 1; fi
