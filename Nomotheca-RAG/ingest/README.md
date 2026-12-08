# Nomotheca legislation ingest

The archive-first ingester described in
[`../12_ingestion-architecture.md`](../12_ingestion-architecture.md): eight country
adapters (FR, ES, IE, LT, NL, EE, FI, IT), contributed documents, Country Reports,
embeddings and translation. Per-country behaviour is in
[`../CLAUDE.md`](../CLAUDE.md) and the `../<Country>_sources_analysis.md` files.

The package is library-first: the CLI calls `ingest_citation` and `ingest_instrument`.
In normal use nobody types these commands: the review application, the scout and the
MCP server submit `ingest`, `embed` and `translate` jobs, and the worker runs this CLI
(ADR 0004). The commands below are what the worker runs, and what a developer can run
by hand.

Acts are ingested by national id, the same command for every country:

```bash
cd Nomotheca-RAG/ingest
export EUROMOD_DATABASE_URL=postgresql://jrc:jrc@localhost:5434/legislation   # or -d on each command
uv run python -m nomotheca_ingest.cli instrument fr JORFTEXT000051168007      # also LEGIARTI…, KALITEXT…, KALIARTI…
uv run python -m nomotheca_ingest.cli instrument es BOE-A-2006-20764          # also regional gazette ids (BOA-d-…, BOCM-m-…)
uv run python -m nomotheca_ingest.cli instrument ie 2024/act/43               # also 2005/act/26/revised, 2007/si/142
uv run python -m nomotheca_ingest.cli instrument lt TAR.C677663D2202
uv run python -m nomotheca_ingest.cli instrument nl BWBR0011353               # also stcrt-2024-39288
uv run python -m nomotheca_ingest.cli canary                                  # freshness canaries of every adapter
uv run python -m nomotheca_ingest.cli status ie                               # apply the Irish Legislation Directory
uv run python -m nomotheca_ingest.cli kali-sync                               # refresh the local KALI copy (FR)
```

## Contributed documents

Country adapters can only ingest what a national portal keys by a national id.
Much of what actually fixes a EUROMOD value is not there: a Unédic circular, a
BOFiP doctrine page, a ministerial arrêté a reviewer saved as PDF. The
`document` subcommand is the path for those. The review application's *Add sources*
tab and the scout reach the same library function (`core.contributed.ingest_document`)
through an `ingest` job.

```bash
cd Nomotheca-RAG/ingest
# a file the reviewer saved (PDF, HTML, Markdown, plain text)
uv run python -m nomotheca_ingest.cli document ./circulaire-2025-01.pdf \
    -j fr --lang fr --title "Circulaire Unédic n° 2025-01" \
    --kind circulaire --valid-from 2025-04-01 -d $EUROMOD_DATABASE_URL

# a URL — fetched by the worker, never by the UI
uv run python -m nomotheca_ingest.cli document \
    "https://bofip.impots.gouv.fr/bofip/2035-PGP.html" \
    -j fr --lang fr --title "BOFiP — BIC" --kind doctrine --valid-from 2026-05-06 \
    -d $EUROMOD_DATABASE_URL

# what would happen, as one `@result {json}` line (the UI's pre-check, through a worker `ingest` job)
uv run python -m nomotheca_ingest.cli route "<url or path>" -d $EUROMOD_DATABASE_URL
```

The two halves of a contributed document are two values in the code: what the
reviewer states (`ContributedFields` — the jurisdiction, language, title, kind,
validity start and optional link, which only mean anything together) and what
was read (`SourceDocument` — the bytes, their content type, where they came
from, the identity derived from them, and the snapshot proving they were
archived). `parse_document(document, fields)` is the whole parse seam.

**Fields.** `--jurisdiction` (retrievability and language configuration —
French in France is not French in Belgium), `--lang` (declared, never
detected), `--title` (suggested from the page title, the PDF metadata or the
file name), `--kind`, `--valid-from` (suggested from a date in the title or the
URL; **a missing one is refused**, never invented), and optionally
`--implements`, the national id of the ingested instrument this document
implements — written as one `implements` instrument relation, for provenance.

**Routing.** A URL is classified before anything is fetched, and again when the
run starts, so the library never trusts the caller. Which domains a member
state publishes on, what its ids look like, which URLs are not one document and
how to recover an id that is not in the path are declared by each adapter as a
`countries.base.UrlSource` — `core/routing.py` names no country, so a new
member state is an adapter and not an edit to the router:

| outcome | what happens |
| --- | --- |
| `contributed` | fetched, archived, parsed, loaded as the reviewer's document |
| `adapter` | handed to that country's adapter by national id — ES `BOE-A-…` or a regional gazette id, NL `BWBR…` or a Staatscourant `stcrt-<year>-<n>`, IE `<year>/act/<n>` or `<year>/si/<n>`, LT `TAR.…`/32-hex, FR `JORFTEXT…`/`LEGIARTI…`/`KALITEXT…`/`KALIARTI…`, and the Estonian, Finnish and Italian portals' ids |
| `refused` | a hint saying what to do instead — a whole Légifrance code (`LEGITEXT…`), a whole convention (`KALICONT…`) or an unresolvable official URL |

**Kinds and the source-trust class.** The reviewer states the kind in their own
country's words; the class follows mechanically and is never stated (ADR 0001).
`other` is deliberately guidance, so an unnamed document can never be granted
statute-level trust by accident.

| hierarchy of norms | FR label | class |
| --- | --- | --- |
| statute | `loi` | `evidence` |
| government regulation | `decret` | `evidence` |
| ministerial order | `arrete` | `evidence` |
| collective agreement (ADR 0006) | `accord_collectif` | `evidence` |
| administrative guidance | `circulaire`, `doctrine` | `guidance` |
| other | `other` | `guidance` |

Each adapter declares its country's table (`contributed_kinds` on the adapter
class); `core.contributed.kinds_by_jurisdiction()` gathers them with the
country-neutral `DEFAULT_KINDS`, and that is what the UI's kind select renders
(it reads the table through an `ingest` job that runs `route`) — nothing keeps a second copy. Country Reports are `context`: still
searchable for query framing, never citable evidence.

**Identity and re-adding.** A URL keys the instrument on its canonical form
(scheme and host lowercased, fragment dropped, trailing slash normalised), so
the same BOFiP page linked with two anchors is one instrument; an upload keys
on `file:<sha256>`. The version key is the content hash, so re-adding an
unchanged document is a no-op reported as "already present", and a page updated
in place becomes a new version that closes the previous one.

**Structure.** HTML is reduced to its main content block — the largest
`<article>`, else `<main>`, else the largest text block — with navigation,
footers, form labels and bare-link blocks dropped; the page as fetched is kept
in the snapshot and once in the first unit's `content_html`. PDFs are extracted
to plain text with `pypdf` (no layout-aware tooling). Headings become one legal
unit each (`#` markers, `<hN>` tags or decimal numbering, whichever the text
uses); a document with no detectable structure is one unit, which is the honest
outcome for an unstructured circular.

**Légifrance ELI URLs** (`/eli/arrete/2020/12/28/CCPD2036946A/jo/texte`) carry a
NOR, not a DILA id. They are resolved to `JORFTEXT…` in three tiers — our own
`instruments.eli` column, an HTTP redirect with browser-like headers, then a
headless browser **only when that request came back 403** — and only the
redirect target is ever read; no Légifrance page content is parsed or stored (ADR 0002). A bare NOR
works too.

**The headless browser** (`core/browser.py`) is the optional `browser` extra, with two
narrow uses: the third tier above (Chromium opens the URL, only its final URL is read),
and contributed PDFs a portal serves to a browser only (`contributed.fetch_in_browser`,
Firefox: sante.gouv.fr's Bulletin officiel). Without it the resolver stops at tier 2 and
such a PDF is refused with a hint; when no browser gets the PDF, the HTML page is never
ingested in its place. The worker image installs it.

```bash
uv sync --extra browser && uv run playwright install chromium firefox
```

**Schema changes** arrive as numbered migrations under `../db/migrations/`; `make upgrade`
(run by `make up*`) applies the ones a database lacks. Nothing is run by hand.

**Spanish regions.** The ES parser files an *Autonómico* act under its community's child
jurisdiction (`ES-GA`, `ES-CN`, …; ADR 0003, migration 0002), and the loader refuses a
code it cannot find. The rows are generated from `countries/es/regions.py`, and
`tests/test_es_regions.py` keeps the two equal.
A regional act resolves like a state one — by BOE id, by a region-qualified
alias (`Ley 3/2021 Asturias`; Aragón has a Ley 3/2021 too, so the bare number
is refused), or by its BOE ELI URL (`boe.es/eli/es-cn/l/2022/12/19/5`, the
one programmatic lookup BOE still answers). BOE consolidates the communities'
framework laws but **not** their annual budget laws: the plain ELI resolves,
the `/con` form does not, and the consolidated API 404s on the id. The
resolver refuses such an ELI and says so; the bare `BOE-A-…` id is ingested from
the daily gazette (`countries/es/diario.py`).

## Translate unit texts to English

`unit_texts` rows arrive in the source language ('fr', 'nl', ...). The batch
translation worker finds every `legal_unit_versions` row without an English text,
translates its best source text (authentic > official translation > machine
translation) with an LLM, and stores the result as an ordinary `unit_texts` row
with `authenticity='machine_translation'`, `source_lang`, `translation_of` and
`mt_engine` filled in, plus its retrieval `chunks` (an `embed` job vectorizes
them afterwards). A translation whose source text changed is stale and is done again.

The LLM connection is the workspace package
[`nomos-llm`](../../nomos-llm/src/nomos_llm/providers.py): models are provider-prefixed
strings (`anthropic/...`, `openai/...`, `azure_openai/...`, `openrouter/...`,
`together/...`, `jrc/...`, or any endpoint declared in `.env` as `<NAME>_LLM_BASE_URL`),
and API keys are read from the process environment or the repo-root `.env`.

> **Normal path: submit a `translate` job to the worker.** Only the worker holds the
> model keys (ADR 0004), and it publishes the models you may pick (`WORKER_MODELS`).
> The job is idempotent: it translates only the versions that have no English text yet.
>
> ```bash
> cd Nomergon-worker
> uv run nomergon submit translate --wait --payload '{"model": "azure_openai/gpt-5.6-luna", "target_lang": "en", "dry_run": true}'   # count first
> uv run nomergon submit translate --wait --payload '{"model": "azure_openai/gpt-5.6-luna", "target_lang": "en"}'
> uv run nomergon events <job-id> --follow
> ```
>
> Payload: `model` (required), `target_lang`, `limit`, `request_timeout`, `dry_run`,
> `jurisdictions`, `concurrency`. `make translate` submits the same job with the default model.
> Follow it with an `embed` job (see "Build embeddings") to vectorize the new chunks.
> The command below is the manual path (no worker, debugging); it needs the keys in
> the repo-root `.env`.

```bash
cd Nomotheca-RAG/ingest
uv sync --extra embeddings --extra translate   # uv sync installs exactly the listed extras
uv run python -m nomotheca_ingest.cli translate run \
	--database-url postgresql://jrc:jrc@localhost:5434/legislation \
	--model=azure_openai/gpt-5.6-luna
```

Use `--dry-run` to count untranslated texts without calling the LLM, `--limit N`
to translate a first batch, and `--target-lang` for another language registered in
`lang_fts_config`. The run is idempotent (already-translated versions are skipped)
and commits after every stored translation, so it can be interrupted and resumed.
Long texts are split into ~6k-character newline-aware segments per LLM call.
A per-text failure is reported and skipped; the command exits non-zero if any
text failed.

## Re-parse the archive

Archive-first means a parser change never needs the source again: `reparse`
replays the stored snapshot bytes through the country parser and the ordinary
idempotent loader.

```bash
cd Nomotheca-RAG/ingest
uv run python -m nomotheca_ingest.cli reparse FR --url-like '%LEGI/ARTI%' \
	--database-url postgresql://jrc:jrc@localhost:5434/legislation
# {"snapshots": 346, "parsed": 346, "loaded": 346, "skipped": 0, "texts_changed": 101}
```

Every snapshot stores the source reference it was fetched for
(`fetch_snapshots.metadata.source_ref`), so any country's archive can be replayed.
Snapshots archived before 16 November 2026 lack it; for those the adapter rebuilds
the reference from the snapshot URL (`source_ref_from_url`), which only FR and ES can
do — refetch the others. Texts whose content changed get their chunks rewritten in
place, which leaves their vectors stale: submit an `embed` job afterwards.
`reparse-documents [-j CC] [--title-like …]` does the same for contributed documents,
and `rechunk [CC]` re-chunks stored texts without parsing. The first use
was Legifrance's **NOTA**: the application note under a consolidated article
(«Conformément au A du II de l'article 4 de la loi n° 2026-103 …, ces
dispositions s'appliquent à l'impôt sur le revenu dû au titre de l'année
2025») is where a code article says which income year it governs, and the
parser used to drop it; it is now a trailing `NOTA :` paragraph of the article
text, so the workflow's income-year proof can read it and a reviewer can tell
note from norm.

## Build embeddings

> **Normal path: submit an `embed` job to the worker.** The worker
> (`Nomergon-worker`, ADR 0004) owns the GPU and the model, and it embeds only the
> chunks that have no vector yet for the chosen model, so the same job fills "the
> missing vectors" after any ingest, `reparse`, `rechunk` or translation:
>
> ```bash
> make up-gpu                                # or make up-cpu; once (from the repo root)
> cd Nomergon-worker
> uv run nomergon submit embed --wait --payload '{"dry_run": true}'   # count what is missing
> uv run nomergon submit embed --wait                                  # embed it (BGE-M3)
> uv run nomergon events <job-id> --follow                             # progress, if not --wait
> ```
>
> Payload: `model_id` (registry id, default 1), `batch_size`, `limit`, `dry_run`,
> `precision`, `authentic_only`. `make embed` and the UI's Jobs page submit the same job. Do not run
> the manual commands below while the worker is embedding or an eval is running: they
> share one GPU and can run out of memory.
>
> The rest of this section is the **manual path** (the CLI the worker itself runs):
> for a machine with no worker, for debugging, and for model-comparison builds with
> options the payload does not expose (`--in-force-on`, `--encode-batch-size`).

Ingestion writes `chunks` synchronously. Vector embeddings are derived afterward with
`embeddings build`. On an Intel Core Ultra 7 265H, prefer OpenVINO
over ONNX for this local CPU path: it is Intel's inference runtime, tends to have
better CPU/iGPU optimization on this hardware, and is directly supported by
`sentence-transformers`. ONNX Runtime is still useful for portability, but it is
not the first choice for this Intel-only workstation setup.

Download the model (Warning: 5Gb)
```bash
hf download BAAI/bge-m3 --local-dir Nomotheca-RAG/ingest/models/bge-m3
```

Run the embedding with PyTorch.
```bash
cd Nomotheca-RAG/ingest
uv sync --extra embeddings
uv run python -m nomotheca_ingest.cli embeddings build \
	--database-url postgresql://jrc:jrc@localhost:5434/legislation \
	--model-path BAAI/bge-m3 \
	--backend torch \
	--batch-size 16
```

Use `--model-path /path/to/local/bge-m3` to point at an already downloaded model.
Use `--dry-run` to count chunks that need fresh embeddings without loading the model
or writing rows.

### Other embedding models

BGE-M3 is registry id 1 of `core/embedding_models.py`; the registry also holds
candidates to compare against it (`embeddings models` lists them: Qwen3-Embedding
0.6B/4B/8B, Arctic-Embed-L v2, multilingual-E5-large-instruct, EmbeddingGemma,
gte-multilingual). `--model <key|id>` builds a model's vectors under its own
`embeddings.model_id`, next to BGE-M3's; the registry carries each model's query
prompt (the query encoder applies it, never the passage build) and fits its
dimension to the 1024-d column (Matryoshka truncation above, zero-padding below —
padding leaves every cosine unchanged). A candidate under evaluation only needs
what evidence retrieval searches:

```bash
UV_PROJECT_ENVIRONMENT=.venv-cuda uv run python -m nomotheca_ingest.cli embeddings build \
	--model qwen3-embedding-0.6b --authentic-only \
	--in-force-on 2025-06-01 --in-force-on 2025-07-01 \
	--batch-size 64 --encode-batch-size 8
```

The last stdout line is `@result {…}` with throughput and peak VRAM. Score it with
`nomokrisis-eval run-embeddings --embedding-model-id <id>` and
`compare-embeddings` (see the Nomokrisis README). Switching production to a
model is `WORKFLOW_EMBEDDING_MODEL_ID=<id>` once its vectors cover the corpus (the
build creates the model's partial HNSW index with its registry row). `--precision auto` keeps fp32 on Pascal (fp16 measured 4x slower
end to end on the 1080 Ti) and never picks fp16 for bf16-trained Qwen3/Gemma.

The two sections below cover an NVIDIA GPU (torch on CUDA) and an Intel CPU (OpenVINO).

### NVIDIA GPU (CUDA)

OpenVINO cannot drive an NVIDIA card — its GPU plugin is Intel-only — so a machine
with an NVIDIA GPU runs the **torch** backend on CUDA instead, and needs no model export. CUDA and CPU torch wheels cannot share one environment
(they are declared as conflicting extras), so the CUDA build gets its own venv:

```bash
cd Nomotheca-RAG/ingest
# An absolute path: in the workspace a relative one resolves from the repo root.
export UV_PROJECT_ENVIRONMENT=$PWD/.venv-cuda
uv sync --package nomotheca-legislation-ingest --extra embeddings-cuda
uv run python -m nomotheca_ingest.cli embeddings build \
	--database-url postgresql://jrc:jrc@localhost:5434/legislation \
	--backend torch \
	--batch-size 64 \
	--encode-batch-size 16
```

Measured on a GTX 1080 Ti: 18.7 chunks/s on the GPU against 0.93 chunks/s on the CPU
(128 French fiscal chunks of about 3.9k characters), about 20 times faster. An encode
batch of 16 was the fastest on that card: raise `--batch-size` (the commit granularity),
not `--encode-batch-size`.

The workspace `.venv` (`uv sync --all-packages --extra embeddings`) keeps CPU torch and
OpenVINO, so everything else in the workspace is unaffected.

With `--backend torch` and no `--device`, the build picks CUDA when a GPU is
visible and CPU otherwise (`--device cpu` forces the old path, `--device cuda:1`
selects a card, `--device auto` is the explicit spelling of the default). The
resolved device is printed on stderr, stdout stays reserved for the `@progress`
protocol:

```
backend=torch device=cuda gpu=NVIDIA GeForce GTX 1080 Ti vram=10.9GiB sm_61 dtype=float32
```

`query_embeddings.py` (the query encoder a developer's workflow run spawns when there
is no worker; with `WORKFLOW_ENCODER=db` the worker's `encode` job answers instead)
makes the same choice: `--backend auto` prefers torch+CUDA when a GPU is
present and falls back to the local OpenVINO export otherwise.

Three things are specific to an old card (Pascal, GTX 10xx):

- **fp32, not fp16.** Pascal (sm_61) runs half precision at 1/64 of its fp32
  rate, so half precision is only requested from Volta (sm_70) on.
- **CUDA 12.6 wheels.** `embeddings-cuda` is routed to the cu126 index because
  the cu128+ channels start at sm_75 and CUDA 13 dropped Pascal outright. A
  torch build without kernels for the installed GPU is rejected at model load,
  with the arch list it does ship, instead of failing mid-run with "no kernel
  image is available for execution on the device".
- **`--encode-batch-size`** caps how many chunks enter one forward pass, so
  `--batch-size` can stay large (it is the commit granularity) without
  overflowing 11 GB of VRAM; it defaults to `--batch-size`. A CUDA
  out-of-memory halves the encode batch and retries instead of losing the run,
  and the smaller size sticks for the remaining batches.

### OpenVINO export

After downloading the model in Nomotheca-RAG/ingest/models/bge-m3 

Export the canonical `BAAI/bge-m3` model to a local OpenVINO directory:

```bash
uv run python scripts/optimize_bge_m3_openvino.py \
	--source-model models/bge-m3 \
	--output-dir models/bge-m3-openvino \
	--device cpu
```

Then build embeddings with the exported model:

```bash
cd Nomotheca-RAG/ingest
uv run python -m nomotheca_ingest.cli embeddings build \
	--database-url postgresql://jrc:jrc@localhost:5434/legislation \
	--model-path models/bge-m3-openvino \
	--backend openvino \
	--device cpu \
	--batch-size 16
```

Measured on an Intel Ultra 7 265H in CPU mode: 13 minutes for 329 chunks.

The command shows a live progress bar by default. Use `--no-progress` when
capturing logs in non-interactive scripts, or `--progress-json` to emit
machine-readable `@progress {json}` lines on stdout (one per encoded batch,
with an upfront total) — the worker turns them into job events, which the
UI's Jobs page shows as a progress bar. `translate run` supports the same two flags.

Use `CPU` first on the Ultra 7 265H. OpenVINO can expose other devices depending
on the installed drivers, but BGE-M3 should be benchmarked before targeting the
iGPU or NPU. If you pass `--device cpu`, OpenVINO will not use the NPU; try
`--device NPU` or `--device AUTO` only after confirming those devices are listed
by your OpenVINO installation. For both export and embedding builds, the script
keeps the SentenceTransformers/Torch wrapper on CPU and forwards `--device` to
the OpenVINO backend; passing `--device NPU` should therefore fail only if
OpenVINO itself cannot see or compile for the NPU.

The export script saves the OpenVINO IR before device validation. If NPU
validation fails because the Intel NPU compiler plugin is missing, the exported
model remains usable on CPU and the script falls back to CPU validation. Add
`--strict-device` if you want the export command to fail instead. The missing
`libopenvino_intel_npu_compiler_loader.so` failure is tracked upstream in
[openvinotoolkit/openvino#36374](https://github.com/openvinotoolkit/openvino/issues/36374);
it means the PyPI Linux OpenVINO package can expose the NPU plugin while omitting
the plugin compiler libraries needed for NPU compilation.

Transformers may print a `fix_mistral_regex=True` warning for this exported
XLM-R/BGE tokenizer. Do not enable that flag for BGE-M3 unless a future
Transformers release fixes it: in the current stack it breaks loading with
`Metaspace object does not support item assignment`. The CLI exposes
`--fix-mistral-regex` only as an opt-in for models that actually need it.

#### Intel NPU

`embeddings build` uses the NPU only when asked (`--device NPU`); the default OpenVINO
device is the CPU. Under WSL2 the NPU is not visible at all (`openvino.Core().available_devices`
lists only `CPU`), so the build must run on native Windows or Linux to try it. BGE-M3 has
dynamic input shapes, which the NPU plugin handles poorly: benchmark before relying on it.
