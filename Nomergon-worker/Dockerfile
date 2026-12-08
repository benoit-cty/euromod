# Nomergon worker image: the one process that holds model credentials and
# loads models (ADR 0004). Build context is the repo root, so the four Python
# packages are copied in and installed into one environment:
#   docker compose --profile gpu build worker        (WORKER_VARIANT=gpu)
#   docker compose --profile cpu build worker-cpu    (WORKER_VARIANT=cpu)
#
# gpu: CUDA comes from the torch cu126 wheels (they bundle the CUDA runtime), so
# a plain Python base is enough; the NVIDIA container toolkit injects the driver
# when the compose service reserves a GPU. cpu: the CPU-only torch wheel, no
# nvidia-* libraries (~4 GB less to download and extract). Chromium is installed for the Légifrance
# tier-3 fallback (ADR 0002).
FROM docker.io/library/python:3.13-slim-bookworm

# gpu or cpu: the extra of Nomergon-worker/pyproject.toml that picks the torch build.
ARG WORKER_VARIANT=gpu

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1 \
    UV_PYTHON_DOWNLOADS=never \
    # BGE-M3 (2.3 GB) is cached in the hf-cache volume, not the image.
    HF_HOME=/models \
    PLAYWRIGHT_BROWSERS_PATH=/ms-playwright \
    NVIDIA_VISIBLE_DEVICES=all \
    NVIDIA_DRIVER_CAPABILITIES=compute,utility \
    NOMOS_REPO_ROOT=/app

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl git \
    && rm -rf /var/lib/apt/lists/*

# Same major as the uv that wrote uv.lock (0.12.x on the dev box).
COPY --from=ghcr.io/astral-sh/uv:0.12 /uv /uvx /bin/

WORKDIR /app

# Layers from the slowest-changing to the fastest, so that a code change rebuilds in about
# a minute instead of reinstalling 9 GB (until 26 Nov 2026 the sources came first, and any
# edit re-ran everything below; /home ran out of space twice that way).
#
# 1. The third-party dependencies, from the one lock (the same lock the test suites run on):
#    the root pyproject + uv.lock and every member's pyproject.toml, no member source.
#    `--no-install-workspace` installs everything but the five workspace packages.
COPY pyproject.toml uv.lock /app/
COPY nomos-llm/pyproject.toml /app/nomos-llm/
COPY Nomotheca-RAG/ingest/pyproject.toml /app/Nomotheca-RAG/ingest/
COPY Nomoscope-agentic-workflow/pipeline/pyproject.toml /app/Nomoscope-agentic-workflow/pipeline/
COPY Nomokrisis-evaluation_pipeline/pyproject.toml /app/Nomokrisis-evaluation_pipeline/
COPY Nomergon-worker/pyproject.toml /app/Nomergon-worker/
COPY mcp-server/pyproject.toml /app/mcp-server/

WORKDIR /app/Nomergon-worker
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --package nomergon-worker --extra "${WORKER_VARIANT}" --no-install-workspace

# 2. Playwright's Chromium and its system libraries (Legifrance ELI tier 3), and Firefox
#    for contributed PDFs a portal serves to a browser only (contributed.fetch_in_browser:
#    sante.gouv.fr's Bulletin officiel). Playwright itself came with step 1.
RUN /app/.venv/bin/playwright install --with-deps chromium firefox \
    && rm -rf /var/lib/apt/lists/*

# 3. The workspace's own code (a few MB; .dockerignore keeps the rest of the repo out of
#    the build context), installed editable on top: seconds.
COPY nomos-llm /app/nomos-llm
COPY Nomotheca-RAG/ingest /app/Nomotheca-RAG/ingest
COPY Nomoscope-agentic-workflow/pipeline /app/Nomoscope-agentic-workflow/pipeline
COPY Nomokrisis-evaluation_pipeline /app/Nomokrisis-evaluation_pipeline
COPY Nomergon-worker /app/Nomergon-worker
COPY mcp-server /app/mcp-server
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --package nomergon-worker --extra "${WORKER_VARIANT}"

# The three CLIs on PATH for `docker exec`: nomergon, nomoscope-workflow, nomokrisis-eval.
ENV PATH="/app/.venv/bin:${PATH}"

VOLUME ["/models"]

ENTRYPOINT ["uv", "run", "--frozen", "--no-dev", "--no-sync", "--package", "nomergon-worker", "nomergon"]
CMD ["serve"]
