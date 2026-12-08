# evaluation_pipeline — Activity 4 (validation dataset + KPIs)

Evaluates the agentic workflow (`Nomoscope-agentic-workflow/pipeline`) against a **golden set** of
parameters with known correct values, and stores KPI results in the existing Postgres
(`legislation` DB, port 5434) under a dedicated `eval` schema — keyed by
`prompt_version`, `agent_version`, `model_provider`, `model_name` and **language**, so
per-language model comparisons (Activity 5) fall out of a SQL view.

Design goal: *simple*. Scoring is pure deterministic code (no LLM judge), storage is
a handful of tables + views in the shared Postgres, and the workflow under test is
reused as-is (same retrieval, prompts, critique and Phoenix tracing).

## Which evaluation is which

There is one pipeline, one scorer and one results store (`eval.*`). It runs on
three datasets that answer three questions, and a run is read through two sets
of numbers.

![The three datasets, the one pipeline and the two readings](../docs/nomos-evaluation-overview.svg)

| | Golden set | Country benchmark | Panel |
|---|---|---|---|
| **Question** | Did a pipeline change break a known hard case? | How much of one country's yearly update can the agent do? | Which model is better? |
| **Cases** | 113 hand-picked parameters (FR 59, ES 17, NL 15, IE 11, LT 11) | Every parameter of one country (FR 345, LT 117) | 250: a fixed stratified draw of 50 per country (FR, ES, IE, LT, NL) from the country benchmarks |
| **Ground truth** | A value a person verified against the law | EUROMOD's own value for year Y | EUROMOD's own value for year Y |
| **What the model sees** | The whole record, the latest EUROMOD value included | Blind: EUROMOD Y-1 only | Blind: EUROMOD Y-1 only |
| **Stored as** | Rows in `eval.golden_cases`, verified in the UI's *Golden set* tab | Built at run time, frozen in `eval.run_cases` | Built at run time, frozen in `eval.run_cases` |
| **Command** | `nomokrisis-eval run` | `run-benchmark FR --year 2025` | `run-benchmark panel --year 2025` |

- **The golden set is a regression test**, not a measure of the job: for an
  unchanged parameter the prompt already shows the answer.
- **The country benchmark is the realistic task** but costly (France takes 6 to
  7 hours per model).
- **The panel is the dataset for comparing models** and for communication; it is
  the one behind [docs/jrc_models_benchmark.md](../docs/jrc_models_benchmark.md)
  from §10.6 on.

The two sets of numbers:

- **Seven KPI rates** (routing, value, date, citation, supportedness,
  hallucination, retrieval recall), for every run, in `eval.run_summary`. They
  say which step failed.
- **Ready to accept** and **wrong proposals**, for blind runs only, in
  `eval.run_headline` and at the top of `benchmark-report`. They say what share
  of the yearly update the agent can handle.

The UI's *Evaluation* tab lists every run with its dataset, the two headline
numbers when the run is blind, and the seven rates. The *Golden set* tab holds
the cases, not results.

The embedding evaluation ([below](#embedding-retrieval-evaluation-dataset)) is
separate: it scores retrieval only and compares embedding models, not LLMs.

**Nothing runtime lives on disk** (ADR 0004). The golden set, its selections, the
retrieval cases, every run and every result are rows in the `eval` schema:

```
eval.golden_selections       one row per (country, kind): the curated / openfisca selection
                             (header + entries, what golden_sources/<cc>.json used to hold)
eval.golden_cases            one row per golden case; the review verdict (verified,
                             reviewed_by, reviewed_at, review_note) is in columns, not in the case
eval.embedding_cases         retrieval cases (query → relevant citations)
eval.runs / run_cases / results   a run's manifest (+ status), its frozen case list, one
                             result per scored case (with the ReviewItem, for `rescore`)
eval.embedding_runs          retrieval-eval runs (manifest + results JSON)
src/nomokrisis_eval/
  schema.py                  GoldenCase / Expected / CaseResult / RunManifest (+ EmbeddingCase)
  golden_store.py            load/save cases, selections, embedding cases; set_verified; golden_set_hash
  import_golden.py           seeds a fresh database from dataset/, dataset_embedding/, golden_sources/
  parameter_store.py         what EUROMOD holds: the record under test, its value on a date,
                             $-constants, deterministic routing against the held value
  golden_drafting.py         what every drafter shares: the case-id rule, record loading,
                             case construction, saving, retiring drafts that stopped building
  build_dataset.py           an LLM (via nomoscope_workflow.llm.run_agent) drafts cases from a trusted document
  openfisca_golden.py        drafts cases from the ingested OpenFisca corpus (no LLM)
  curated_golden.py          drafts cases from the hand-curated selection (no LLM)
  scoring.py                 KPI scoring (pure functions)
  runner.py                  drives nomoscope_workflow.run_parameter over the set, resumable from the DB
  summary.py                 the console KPI summary (mapped column by column onto eval.run_summary)
  benchmark.py               blind EUROMOD Y-1 -> Y benchmark cases and their report
  embedding_eval.py          ranks golden chunks under fts / vector / hybrid search; golden-derived
                             cases; side-by-side comparison of embedding models
  db.py                      Postgres persistence (eval.runs / run_cases / results / embedding_runs)
  cli.py                     the `nomokrisis-eval` entry point; the commands live in commands/:
    commands/golden.py         init-db | import-golden | build-dataset | build-openfisca-dataset
                               | build-curated-dataset | verify | list-cases | selections
                               | selection-export | selection-import | label-cases
    commands/runs.py           run | run-benchmark | benchmark-report | list-runs | resume
                               | rescore | report
    commands/embeddings.py     list-embedding-cases | build-embedding-cases | compare-embeddings
                               | run-embeddings
db/eval_schema.sql           tables + the eval.run_summary and eval.run_headline views (the UI read surface)
dataset/, dataset_embedding/, golden_sources/   seed fixtures for a fresh database (after
                             `docker compose down -v`), loaded by `import-golden` — NOT the
                             system of record (see "Seeding a fresh database" below)
```

`eval.runs.eval_version` reads `<EVAL_VERSION>+scoring.<hash>` (e.g.
`0.2.0+scoring.1a2b3c4d`): the hand-bumped version plus the first 8 hex digits of
the SHA-256 of `scoring.py`, so two runs carry the same string only when the same
rules scored them. A `rescore --write` moves the run's `eval_version` with its
results. Runs stored before 17 Nov 2026 all read `0.1.0` whatever rules scored them.

Commands a worker job wraps (`run`, `resume`, the three builders, `import-golden`,
`run-embeddings`) end with one `@result {json}` line on stdout — `{"run_id": …}` for
runs, `{"written": n}` for the builders — and `run` emits `@progress {…}` per case.

## Quick start

```bash
cd Nomokrisis-evaluation_pipeline
uv run nomokrisis-eval init-db                                  # create eval schema (DB must be up)
uv run nomokrisis-eval import-golden --dry-run                  # fresh DB only: seed fixtures -> eval.* (drop --dry-run to write)
uv run nomokrisis-eval list-cases                               # inspect the golden set
uv run nomokrisis-eval run --as-of 2025-06-01 --model mock/extractor    # offline smoke run
uv run nomokrisis-eval run --as-of 2025-06-01 --model azure_openai/gpt-5.6-luna --language fr
uv run nomokrisis-eval list-runs                                # eval.runs + their progress
uv run nomokrisis-eval resume                                   # continue the last unfinished run
uv run nomokrisis-eval report                                   # KPI summary per (run, language)
```

Every run is a row in `eval.runs` holding the reproducibility manifest — pinned model,
prompt/agent versions, the **golden set hash** (`dataset_version`: sha256 over the
cases it froze, verdict stripped, 12 hex) and git commit — the "run manifest" required
by `04_activity4_validation.md`. `submitted_by` is the database login (`current_user`).

### Progress and resuming

A run prints one line per case as it goes — position, case id, routing outcome, the four
scored KPIs (`✓` correct, `✗` wrong, `·` not exercised), the case latency and an ETA:

```
[  7/47] fr_tin_tinto_rate1_2025-06-01          extracted   routing✓ value✓ date✓ cite✗   12.4s  eta 8m21s
```

The workflow's own per-step chatter is silenced during an evaluation so those lines stay
readable; pass `--verbose` to see every `frame → retrieve → propose → …` step as well.

Runs are crash-safe. The `eval.runs` row (`status='running'`) and the frozen case list
(`eval.run_cases`) are written before the first case, and each scored case is upserted
into `eval.results` as it lands, so a Ctrl-C, a crash or an API outage costs at most the
case in flight:

```bash
uv run nomokrisis-eval resume                     # the most recent unfinished run
uv run nomokrisis-eval resume eval-2025…-abc123   # a specific one
```

`resume` replays the run's *frozen* case list — not whatever the dataset filters would
select today — and reuses the original manifest, so a resumed run stays one comparable
(model, prompt, agent, dataset) data point; it warns if the golden set hash changed
meanwhile. Only unscored cases are re-run, and every write is an upsert keyed on
`(run, case)`, so resuming twice is harmless.

## Golden dataset

One row per case in `eval.golden_cases`: the `parameter_target` to run (`euromod://…`
for one parameter in the params DB, `group:<group_id>` for a bracket schedule assembled
from `params.parameter_groups`), the `as_of` date, and an `expected` block (routing,
value, valid_from, acceptable citations). The review verdict is in its own columns and
`golden_store.save_case` cannot touch it; only `verify` / the UI (`set_verified`, reviewer
= `current_user`) can. Composition follows
the Activity 4 plan: stratify by type (scalar / bracket), difficulty (`plain` / `combine`
/ `table`), and source class; include **no-change cases** (`routing: unchanged`) and
`not_found` / `national_team_source` routing traps.

Cases are generated from a **golden selection** — one row per `(country, kind)` in
`eval.golden_selections`, `kind` = `openfisca` (FR) or `curated` (IE, LT, ES, NL),
holding the header and the entries of what used to be `golden_sources/<cc>.json`.
The row is still edited as that file, round-tripped through the CLI:

```bash
uv run nomokrisis-eval selections                              # country, kind, entries, updated_at, updated_by
uv run nomokrisis-eval selection-export ES --out /tmp/es.json  # the row in the old file shape (header keys + "entries")
                                                               # --kind curated|openfisca when a country has both
#   ... edit /tmp/es.json ...
uv run nomokrisis-eval selection-import /tmp/es.json           # country/kind from its header (`country`, `corpus`),
                                                               # else from the file name (openfisca_fr.json); --country/--kind override
uv run nomokrisis-eval build-curated-dataset --country ES --year 2025    # the import reminds you; rebuild, read every skip
```

Never edit the case rows directly: a rebuild overwrites them, and the verdict columns are
the reviewer's. The `golden_set_<CC>.md` files stay in git as the rationale behind each
selection. Ground truth flows one way: selection → builder → `eval.golden_cases` → human
verdict.

### Building it with an LLM

`build-dataset` drafts cases from a *trusted* source document (EUROMOD country report
excerpt, national-team notes, or a pasted consolidated article):

```bash
uv run nomokrisis-eval build-dataset docs/fr_country_report_2025.md --country FR --as-of 2025-06-01 \
    --target 'euromod://FR/ConstDef_fr/def_const/$PSS' --target group:FR:tinkt_fr:tin_schedule
```

- One structured-output call per parameter (`--target`, default: every parameter of the
  country in the params DB), through `nomoscope_workflow.llm.run_agent` like every other
  LLM call in the system; the model extracts value / valid_from / citations **only from
  the document**.
- Expected *routing* is computed deterministically by diffing against the parameter's
  recorded value — the model never decides routing.
- Drafts are saved with `verified = false`. A human flips it after checking; `run`
  evaluates verified cases only (default) — that's the freeze.
- **Rebuilding preserves the human verdict** when the ground truth is unchanged, and
  resets it the moment `expected`, `parameter_target` or `as_of` moves
  (`golden_store.save_drafted_case`) — a review approved a specific value, not a case
  id. The reset is printed; act on it, or `--verified-only` silently drops the case from
  the next run.
- Model: provider-prefixed, `EVAL_BUILDER_MODEL`, else `WORKFLOW_MODEL`, by default (`--model` /
  `EVAL_BUILDER_MODEL`); `mock/…` is refused — a mock cannot read the document, so its
  output would be a fabricated ground truth. The key lives on the worker (ADR 0004).

### Building it from OpenFisca-France

`build-openfisca-dataset` drafts cases from the **OpenFisca corpus already
ingested into `params.external_*`** (`nomoscope-workflow ingest-openfisca`;
2,836 FR parameters, 19,391 value points, 16,788 references at a pinned git
commit). OpenFisca is a human-curated parameter database with per-date values
*and* per-date `LEGIARTI`/`JORFTEXT` references — exactly the
`(value, effective date, citation)` triple a golden case needs, at scale and
with no LLM in the loop.

```bash
# 0. the parameter store must hold the parameters under test (once per DB reset)
cd ../Nomoscope-agentic-workflow/pipeline
uv run nomoscope-workflow ingest-params ../../extracted_parameters/enriched/FR.enriched.json
uv run nomoscope-workflow ingest-params ../../extracted_parameters/curated/FR.in_function.json
uv run nomoscope-workflow curate-params curation/FR.curation.yaml

# 1. suggest EUROMOD <-> OpenFisca links (workflow package, writes params.parameter_links);
#    the seed is the FR openfisca selection, exported as a file
(cd ../../Nomokrisis-evaluation_pipeline && uv run nomokrisis-eval selection-export FR --kind openfisca --out /tmp/openfisca_fr.json)
uv run nomoscope-workflow match-openfisca --seed /tmp/openfisca_fr.json

# 2. draft the golden set from those links
cd -
uv run nomokrisis-eval build-openfisca-dataset --year 2025 --country FR            # 50 drafts, verified=false
uv run nomokrisis-eval build-openfisca-dataset --year 2025 --country FR --curated-only
```

- **Linking** is value-fingerprint matching plus a curated seed — the FR `openfisca`
  selection row (`selection-export FR --kind openfisca`):
  both sides hold multi-year numeric histories, so a link is proposed when the
  same value appears in the same year on both sides at least three times. The
  seed file pins the families that no fingerprint can find on its own — the
  ones the JRC asked for by name (barème IR, CDHR, CEHR, SMIC, PSS) and
  EUROMOD's derived constants (`$tsc_group2_lim` is 3× the monthly PSS, carried
  as `factor`).
- **The parameter under test always comes from the parameter store**, never
  from a hand-authored file: `model_target` for a single parameter, `group_id`
  for a bracket schedule assembled from `params.parameter_groups` (the FR barème
  is 4 thresholds + 5 rates in the export; its `groups` block is the only place
  it exists as an object — `paramdb.load_group_record`). Parameters EUROMOD
  defines *inside functions* rather than as named constants, which the connector
  cannot export at all (CDHR), reach the store through
  [extracted_parameters/curated/FR.in_function.json](../extracted_parameters/curated/FR.in_function.json)
  via the ordinary `ingest-params` + `curate-params` path. Records are
  materialized under `data/parameters/eval/` because the workflow entry point
  takes a path — a derived artifact regenerated on every build, like
  `run-targets`' `data/parameters/db/`.
- **Ground truth** is re-derived from the parameter's own `temporal_basis`,
  never from the link: `income_year` parameters expect the OpenFisca value keyed
  `<year>-01-01` (income year, which is also the pipeline's back-dated
  `valid_from`), `in_force` ones the value in force at `as_of`. OpenFisca stores
  change points only, so "the value at D" always means the latest entry at or
  before D.
- **Routing** is computed by comparing that value against what EUROMOD holds at
  `as_of` — the model never decides it. A parameter whose EUROMOD value is a
  formula or FYA weighted average is *skipped with a reason* rather than guessed
  (see §2 of the limitations below).
- **Citations** are resolved against the legislation DB: an OpenFisca reference
  id that maps to a `legal_units.citation` becomes the expected citation; an
  instrument-level id that is not ingested yet is kept anyway (the case then
  scores an honest retrieval miss); an article-level id of an act we do not hold
  is recorded as provenance only, because no string the pipeline could produce
  would match it.
- Every case is `verified: false` with its provenance in `notes` (OpenFisca
  path, component, scale, the reference titles, what did not resolve).
  **OpenFisca is curated, not the law** — it is occasionally wrong or lagging,
  which is why nothing counts until a human accepts it.

### Building it by hand (countries with no external corpus)

Ireland and Lithuania have no OpenFisca package, so their ground truth is
hand-curated from the acts themselves into the `curated` selection row of
`eval.golden_selections` (`"corpus": "curated"`; edited through
`selection-export` / `selection-import`, see above) — 10
parameters each, in increasing pipeline difficulty, rationale per entry in
[golden_set_IE.md](golden_set_IE.md) / [golden_set_LT.md](golden_set_LT.md).
`build-curated-dataset` turns the selection into cases (it exits 1 naming
`selection-import` when the country has no selection row yet). Adding a country end
to end (readiness gate, selection spread across the difficulty ladder,
curation overlay, rationale doc, build, smoke run) is the `add-golden-country`
skill in [.claude/skills/add-golden-country/](../.claude/skills/add-golden-country/SKILL.md).

```bash
# 0. the parameter store must hold the parameters under test (once per DB reset)
cd ../Nomoscope-agentic-workflow/pipeline
uv run nomoscope-workflow ingest-params ../../extracted_parameters/enriched/LT.enriched.json
uv run nomoscope-workflow curate-params curation/LT.curation.yaml   # national_team flags

# 1. (when the selection changed) export, edit, import it
cd -
uv run nomokrisis-eval selection-export LT --out /tmp/lt.json
uv run nomokrisis-eval selection-import /tmp/lt.json

# 2. draft the cases (verified=false)
uv run nomokrisis-eval build-curated-dataset --country LT --year 2025
uv run nomokrisis-eval build-curated-dataset --country IE --year 2025
```

Same guarantees as the OpenFisca drafter, minus the corpus: the parameter under
test is loaded from the params DB by its `parameter_target`, and the value
EUROMOD holds at `as_of` is written into the case notes so the reviewer sees it
at the gate. What differs:

- **Ground truth is the selection entry's `expected_value`** — the LAW's value,
  cross-checked against the act text. An entry that states none (or `null`)
  leaves the value leg *unscored* rather than freezing EUROMOD's own value into
  the golden set: `bch_amt1`, `tco_t_01131`, `xcc_amt1` and the LT PIT schedule
  are routing-only cases today.
- **Routing comes from the selection** — these sets exist to pin traps the
  deterministic drafter refuses to guess (percent strings, mid-year steps,
  derived values). It is cross-checked against `route_against_current`, and a
  disagreement now **skips the entry** rather than warning: ground truth the
  drafter believes is wrong must never reach a run. (It used to warn, and nine
  contested entries were verified straight through.)

  The routing to state is the pipeline's question — *does the proposal differ
  from the value EUROMOD currently holds?* — not *did the law change this year?*
  The system-year N export already encodes the law of year N, so a parameter the
  legislature changed for N and that EUROMOD already carries is `unchanged`: the
  pipeline's job there is to re-confirm it with a citation, and the difficulty of
  the case still lands on the value, citation and retrieval legs. Reserve
  `changed` for parameters where EUROMOD is genuinely stale. Best of all, omit
  `routing:` and let `route_against_current` decide.
- **`corpus_available: false`** marks an entry whose stating act is not ingested
  (IE's electricity credit, LT's `mms` and `basicpens`). The case still runs —
  that is how ingest progress becomes a KPI delta — but it is excluded from the
  "source in corpus" KPI slice instead of being counted as a model failure.
- **A period difference is not a disagreement**: EUROMOD's stored scalar is a
  bare magnitude (the `#y` of `8964#y` lives in the unit), so `8964` against a
  curated `747#m` suppresses the cross-check with a warning instead of raising
  a false alarm — while IE's `27383` against the law's `27382#y` stays the real
  difference it is.
- A `national_team_source` expectation warns when the store does not flag the
  parameter (no `curation/IE.curation.yaml` exists yet — IE's `tco_ie` family
  is still unflagged, LT's `xcc_lt` is curated).

### Reviewing drafts (validation UI → *Golden set* tab)

Install the UI dependencies:
```bash
sudo apt install -y libwebkit2gtk-4.1-dev build-essential curl wget file libxdo-dev \
  libssl-dev libayatana-appindicator3-dev librsvg2-dev libgtk-3-dev pkg-config
```

The UI reads `eval.golden_cases` and writes the verdict into its columns
(`golden_store.set_verified`; the reviewer is the analyst's database login):

```bash
cd ../Nomoscope-agentic-workflow/ui && npm run tauri dev    # WSL: prefix LIBGL_ALWAYS_SOFTWARE=1
```

Each case shows the parameter under test, **the value EUROMOD holds next to the
value OpenFisca states**, the expected routing/date/citations, Legifrance
deep-links for every cited act, and the draft's provenance. *Accept* sets
`verified: true`; *Reject* leaves it false but stamps `reviewed_by`, so
"a human said no" stays distinct from "nobody has looked yet". Both write only
the verdict columns, so the rest of the case survives untouched; a verified
case is in the frozen set from the next `run` on.

Same thing without the GUI:

```bash
uv run nomokrisis-eval verify fr_constdef_pss_2025-06-01 --note "checked against the arrêté"
uv run nomokrisis-eval verify fr_tinkt_tin_rate1_2025-06-01 --unverify
```

### Seeding a fresh database

`dataset/`, `dataset_embedding/` and `golden_sources/` are **seed fixtures for a fresh
database** — after `docker compose down -v`, they are the only in-repo way to get a
golden set back. They are **not the system of record**: the `eval` tables are, and the
files are a frozen snapshot of the golden set as it was kept in git before ADR 0004.
They are not updated when a case is redrafted or verified, and they are not copied into
the worker image.

`nomokrisis-eval import-golden [--dry-run]` upserts them into the tables —
selections (`<cc>.json` → kind `curated`, `openfisca_<cc>.json` → kind `openfisca`),
cases with the verdict their file records, retrieval cases — mapping each case's
`parameter_file` to a `parameter_target` (the materialized file's `information.model_target`,
a group id mapped back through `params.parameter_groups`; failing that, the case id
matched against the selection entries; else reported and skipped). Idempotent. On a
database that already holds the golden set, do not run it: every edit to a selection
goes through `selection-export` / `selection-import`, then a rebuild. The
`parameter_file` key the fixtures carry is accepted by `import-golden` alone
(`GoldenCase._legacy_parameter_file`); anywhere else it fails loudly.

## Embedding (retrieval) evaluation dataset

`retrieval_recall_pct` above measures retrieval only through a full workflow run.
`dataset_embedding/` isolates the Activity 2 retrieval layer: one JSON per case
with a search **query** and the exact `legal_units.citation` string(s) of the
chunk(s) a correct retriever must surface. No LLM, no parameter files — each
case is ranked under three methods over the same as-of/country/lang candidate
pool the production pipeline uses (Country Reports excluded):

- `fts` — FTS-only leg (is BM25-ish text search enough?)
- `vector` — pure cosine ranking over `embeddings` (**the embedding eval proper**:
  this is the number that moves when the embedding model or backend changes)
- `hybrid` — the production RRF fusion (what the workflow actually retrieves with)

```bash
cd Nomokrisis-evaluation_pipeline
uv run nomokrisis-eval build-embedding-cases                    # golden cases -> golden:<id> retrieval cases
uv run nomokrisis-eval list-embedding-cases
uv run nomokrisis-eval run-embeddings --verified-only --k 15    # BGE-M3 (model_id 1); spawns the ingest query encoder
uv run nomokrisis-eval run-embeddings --embedding-model-id 99   # in-SQL placeholder embedder, no encoder needed
uv run nomokrisis-eval compare-embeddings                       # latest run of every model, side by side
```

Metrics per (query language, method): `hit@1`, `hit@3`, `hit@k`, `MRR`. `hit@3`
is the production cut — the hybrid fusion guarantees the vector leg's top 3 a
place in what the model reads. Per-case output also shows the candidate-pool
size and how much of it is embedded — "ingested but not embedded" is the most
common cause of a vector miss (same failure mode as `/debug-phoenix-trace`).
Cases come from `eval.embedding_cases`; each run's manifest (model name, case-set
hash, median query-encoding latency) + per-case results are stored as JSON in
`eval.embedding_runs`.

### Comparing embedding models

The embedding model is a registry id (`nomotheca-ingest embeddings models`, in
`nomotheca_ingest/core/embedding_models.py`): 1 = BGE-M3, 2 = Qwen3-Embedding-0.6B,
5 = Arctic-Embed-L v2, … Each model's chunk vectors live under its own
`embeddings.model_id`, and its queries are encoded with its own query prompt, so
a comparison is: build the candidate's vectors, score it, compare.

```bash
cd Nomotheca-RAG/ingest     # the GPU environment; the build only needs what the cases search
UV_PROJECT_ENVIRONMENT=.venv-cuda uv run python -m nomotheca_ingest.cli embeddings build \
  --model qwen3-embedding-0.6b --authentic-only --in-force-on 2025-06-01 --in-force-on 2025-07-01 \
  --batch-size 64 --encode-batch-size 8
cd ../../Nomokrisis-evaluation_pipeline
uv run nomokrisis-eval run-embeddings --embedding-model-id 2 --verified-only --k 15
uv run nomokrisis-eval compare-embeddings --method vector      # or hybrid: what the workflow retrieves with
```

(Through the worker: `nomergon submit embed --payload '{"model_id": 2, "authentic_only": true}'`,
then an `eval`-style run with `WORKFLOW_ENCODER=db` — the encode lane loads a
non-default model on its first query.)

`build-embedding-cases` turns every verified golden case that expects a
citation into a retrieval case, searched with **the query the workflow's
`frame` step builds for that parameter** (`pipeline.frame_query`), on the date
(`_retrieval_as_of`: 1 July after the income year for income-year parameters)
and jurisdiction scope a run would search. The golden citations are resolved to
exact `legal_units.citation` strings in that corpus — an exact match wins over
the main eval's containment (so `CGI, art. 197` does not also accept `197 A`),
and a citation naming more than three articles (`VSDĮ`, a bare `JORFTEXT…`) is
instrument-level and dropped. `derived` / `national_team_source` routings,
`corpus_available: false` cases and cases with no pinpoint citation left are
skipped with the reason printed. Re-run it after a golden-set or corpus change.

`--reranker bge-reranker-v2-m3|qwen3-reranker-0.6b` (registry:
`nomotheca_ingest/core/rerankers.py`) adds two legs: `rerank`, the hybrid
candidates (`--rerank-pool`, default 50) re-ordered by the cross-encoder and cut
at k, and `pool`, where the relevant chunk sits in that uncut list — its `found`
column is the reranker's ceiling. The scorer runs as a JSON-lines subprocess
(`nomotheca_ingest.rerank`, via `query_encoder.rerank`); nothing in production
uses one. On 2026-09-29 both made BGE-M3's hybrid order worse (MRR 0.49 → 0.36 /
0.21) at 5–8 s per query on the 1080 Ti — see §5.6 of
`Nomotheca-RAG/RAG_architecture_and_implementation.md`.

`compare-embeddings` only counts the cases every compared run scored. The FR
share is dominated by the barème family (15 near-identical CGI art. 197 cases):
read the per-language rows, not just `all`.

The vector leg is ranked **exactly** over one country's candidates. Before
2026-09-29 it ordered by `e.embedding <=> q`, which let the planner walk
BGE-M3's HNSW index: the 40 nearest chunks of the whole corpus, filtered
afterwards — a Lithuanian query got 2 rows out of 15. Vector scores of earlier
`run-embeddings` runs understate BGE-M3; the production vector leg
(`retrieval._VEC_CTE_QVEC`, ranked inside a window function) never takes the
index and was not affected.

Case-design rules:

- `expected_citations` are matched with **strict normalised equality** (not the
  golden set's containment match) so `art. 2` never claims `art. 20` — write
  them exactly as stored in `legal_units.citation`.
- `language` is the query language, `corpus_lang` the searched texts (defaults
  to `language`); set both for **cross-lingual** cases (en query over the fr
  corpus) — BGE-M3's multilingual space is exactly what those test.
- Paraphrase, don't quote: a query copied verbatim from the chunk hands the win
  to FTS and measures nothing about embeddings.
- Same human gate as the golden set (`verified: false` drafts → review → flip),
  but `run-embeddings` includes drafts by default: this eval is diagnostic
  tooling, not the contractual KPI freeze.

The seed set (10 cases) has real discriminative power only for FR (~1,200-chunk
pool, incl. one cross-lingual and one amending-act needle); the BE/ES/IE/NL/LT
cases are single-chunk smoke tests until those corpora are ingested for real.

## KPIs (per case, aggregated per language in `eval.run_summary`)

| KPI | Meaning |
|---|---|
| `routing_pct` | changed / unchanged / new / not_found / national_team_source classified correctly |
| `value_pct` | normalised scalar match (rel. 1e-6) or bracket structure+cell match |
| `date_pct` | proposed `valid_from` equals the expected effective date. **Not scored when both sides route `unchanged`** — see below |
| `citation_pct` | pinpoint citation (instrument + article) matches an accepted one |
| `extract_verbatim_pct` | the cited chunk contains the supporting extract character-for-character. Purely mechanical |
| `supportedness_pct` | `extract_verbatim` **and** the critique model's judgement that the extract supports the value |
| `critique_pass_pct` | the critique's overall verdict (dates, units, sanity) |
| `hallucination_pct` | value proposed whose extract is **not** verbatim in the cited chunk (lower is better) |
| `retrieval_recall_pct` | ground-truth citation present in the retrieval trace (recall@k — the most diagnostic number) |
| `abstentions` | cases where the pipeline refused rather than guessed, on a case that has a ground-truth value |
| `cases_no_corpus`, `cases_undocumented`, `routing_pct_ready`, `value_pct_ready`, `citation_pct_ready` | the readiness split — see below |
| `avg_latency_ms` | wall-clock per parameter |

KPIs a case doesn't exercise are stored as `NULL` and excluded from the rate (e.g. no
`citation_pct` contribution from a case with no accepted citations).

### Difficulty and hazards

`eval.run_difficulty` and `eval.run_hazards` break the **ready** cases down two ways, both
assigned from the ground truth and never from a run's outcome:

- `difficulty`, ordered by the work demanded — `verbatim` · `combine` · `derive` · `table`
- `hazards`, orthogonal flags that compose — `income_year` · `mid_year_change` ·
  `budget_act_window` · `cross_instrument` · `unit_conversion`

`nomokrisis-eval label-cases` drafts both from the expected value, the citations and the
parameter's `temporal_basis`, printing its reasoning; `--apply` writes them. Three hazards
are invisible to it and stay with a human, and it will not touch a label set by hand in
the selection entry (`labels_drafted: false`). The predecessor field was assigned as
`"table" if brackets else "plain"` and put 58 of 67 cases in one bucket — if every bucket
scores alike, suspect the labels before the axis.

### Three things the raw rates do not say

Reviewing the first real run (`azure_openai/Mistral-Large-3`, 67 cases) showed a
54% routing / 52% value / 27% date headline that was mostly artifact. The
`/review-eval` skill is the full procedure; the three structural points:

**1. Model quality and golden-set readiness are different measurements.** Two states say a
case cannot measure a model at all: `no_corpus` (`corpus_available: false` — the act is not
ingested, so no model could answer) and `undocumented` (no ground-truth citation was ever
recorded, so `retrieval_hit` is unscorable and nobody established where the answer lives).
`GoldenCase.readiness` derives both; every rate is recomputed over the `ready` cases alone.
On that run: **73% routing / 73% value over the 45 cases whose source was in the corpus,
11% / 11% over the 18 where it was not.** Quote both numbers or neither.

Readiness was also, empirically, the *only* axis with real explanatory power on that run —
citation count and corpus availability were the same population, and split 14% / 65% / 80%
routing at zero / one / two citations, while every candidate difficulty axis was flat.

**2. The date leg is meaningless on an `unchanged` verdict.** `pipeline._unchanged_window`
deliberately keeps the validity window EUROMOD already holds — the citation re-confirms
the value, it does not restart it — while the golden `valid_from` is the date the law
made the value effective. EUROMOD's windows are system-year rows, so the two agree only
by coincidence (4 of 26 cases). `score_item` now leaves the leg unscored there.

**3. `supportedness` and `critique_pass` are LLM-assisted.** `citation_verified` is the
mechanical verbatim check ANDed with the critique model's `citation_supports_value`, and
by default the critique model *is* the model under test — it grades itself. Only
`extract_verbatim` and `hallucination` are pure code. For cross-model comparison
(Activity 5) pin one judge with `EVAL_CRITIQUE_MODEL`; the manifest records which model
critiqued so old runs stay interpretable.

### Re-scoring past runs

Every `eval.results` row keeps the `ReviewItem` the pipeline produced, so a fix to
`scoring.py` can be applied to finished runs without re-spending their tokens:

```bash
uv run nomokrisis-eval rescore <run-id>          # dry run: prints the KPI delta
uv run nomokrisis-eval rescore <run-id> --write  # upsert the new scores into eval.results
```

It replays against the run's **frozen** `eval.run_cases`, so the delta is the effect of
the scoring change alone. To measure a golden-set change, start a new run.

## Country benchmark (blind, every parameter)

The golden set measures a model on hand-picked cases. The benchmark asks what a country
team asks each year: starting from EUROMOD Y-1, does the workflow find what the law
changed for Y — over **every** parameter of the country?

```bash
uv run nomokrisis-eval run-benchmark FR --year 2025 --model mock/extractor --dry-run    # list the cases
uv run nomokrisis-eval run-benchmark FR --year 2025 --model azure_openai/gpt-5.6-luna --sample 20 --seed 1
uv run nomokrisis-eval run-benchmark FR --year 2025 --model azure_openai/gpt-5.6-luna  # all (resume works)
uv run nomokrisis-eval benchmark-report <run-id>
uv run nomokrisis-eval compare <run-a> <run-b>    # what a change bought and cost: outcomes, tokens, flipped cases
```

- **Blind.** The run's `blind_before` (1 January of Y, in `eval.runs`) hides every value
  row from Y on (`paramdb.blind_record`): the prompt's current value, the frame's known
  citations and the diff's routing all read EUROMOD Y-1. A golden-set run sees the whole
  record — its prompt shows the latest EUROMOD value, which for an unchanged parameter
  is already the answer.
- **Cases are built, not stored** (`benchmark.build_cases`): one per parameter with a
  value in force on 1 July Y, one per bracket schedule (its member constants are
  skipped). `expected.value` = EUROMOD Y; `expected.routing` = changed / unchanged / new
  against Y-1, or the pipeline's own `national_team_source` / `derived` short-circuit
  (routing scored only). The frozen list lives in `eval.run_cases` like any run's.
- **Mid-year changes.** EUROMOD stores `(59.87*9+60.59*3)/12#m`; the law states a point
  value. The component in force on the reference date is in `expected.accept` and scores
  `value_correct` with `value_alternative` set.
- **OpenFisca arbitrates, never decides.** `expected.openfisca` is the linked OpenFisca
  value on the same date (validated link first, then best score; income-year parameters
  read 1 January of the income year). The result records `openfisca_agrees` (proposal)
  and `euromod_openfisca_agree`; `benchmark-report` counts, for every disagreement
  between workflow and EUROMOD, which side OpenFisca takes. Links are mostly unvalidated
  suggestions — check one before calling EUROMOD wrong in public.

`benchmark-report` prints the matrix (EUROMOD changed / kept × workflow same value /
different value / kept Y-1 value / not found / rejected / error), coverage (answers
backed by a verbatim quote), change recall, precision, and a per-policy breakdown.

## Does Phoenix help?

Yes — and it's already running (`docker compose up -d`, http://localhost:6006). The
division of labour is:

- **Phoenix = traces** (debugging): the eval runner reuses the workflow's OTel tracing,
  so every eval case produces a full retrieve→propose→critique trace under the
  `nomokrisis-evaluation` project. When a KPI drops, open the trace for that case.
- **Postgres = scores** (the KPI record): versioned, queryable, joins with the rest of
  the stack, and directly readable by the Tauri app. This is what the KPI report and
  Activity 5 comparisons are built from.

Phoenix also has its own datasets/experiments feature; we deliberately don't use it for
scoring to keep the pipeline simple and the results in one place. Revisit only if we
later want LLM-judge evals.

## Displaying results in the Tauri app

`eval.run_summary` and `eval.run_headline` are the UI read surface, and the app's
**Evaluation tab** reads them: `db/eval.rs::eval_runs` lists runs with their dataset
(golden set, country benchmark, panel), the two headline numbers of a blind run and
whole-run KPI rates; `db/eval.rs::eval_run_detail` adds the per-(language, country)
breakdown plus every case row (with the `details` JSONB for drill-down).
`eval.run_headline` mirrors `benchmark.summarize_benchmark`, and a test in
`tests/test_schema_in_step.py` compares the two. A one-country panel run
(`run-benchmark NL,`) is labelled a country benchmark unless it kept its default notes:
the run does not record which of the two it was. The Svelte side is
`ui/src/lib/components/EvalTab.svelte`: runs table → KPI cards → per-language table →
expandable per-case list with a failures-only filter. Exercised by the
`eval_queries_smoke` cargo test against the live stack.

## Configuration (env vars, `.env` at repo root or here)

| Var | Default | |
|---|---|---|
| `EVAL_DATABASE_URL` | falls back to `WORKFLOW_DATABASE_URL`, then `postgresql://jrc:jrc@localhost:5434/legislation` | the golden set, the runs and the results |
| `EVAL_BUILDER_MODEL` | `WORKFLOW_MODEL` | provider-prefixed drafting model (`mock/` refused) |
| `EVAL_CRITIQUE_MODEL` | _(empty — the model under test critiques itself)_ | pin one judge so `supportedness`/`critique_pass` are comparable across models |
| `EVAL_PHOENIX_PROJECT` | `nomokrisis-evaluation` | Phoenix project for eval traces |

## Tests

```bash
uv run --extra test pytest
```

## Limitations: what we can (and cannot) do with EUROMOD parameters

Findings from the FR deep-dive (`Nomotheca-RAG/country_reports/FR_parameter_matching.md`, matching
`extracted_parameters/FR.policy.json` — 702 parameters — against the Y16 country report).
They bound what this pipeline can honestly evaluate.

### 1. The extraction only sees named constants

Every `model_target` is a `def_const` constant. Parameters defined *inside* EUROMOD
functions never appear — for FR that includes the **IRPP bracket schedule, the quotient
familial ceilings, BMAF and the 2025 CDHR minimum tax**: the most politically salient,
yearly-updated numbers in the system. Until the connector exports in-function parameters,
golden cases can only cover what `def_const` exposes; the headline tax schedule is
untestable through the JSON.

### 2. Stored values are not legal values

- **Mid-year changes are stored as weighted averages** (FYA), e.g. SMIC 2024 =
  `(1766.92*10+1801.80*2)/12#m`. The averaged number appears in **no legal text**; a RAG
  that retrieves both décrets correctly still won't string-match the stored value.
- **~75 % of FR parameters (530/702) hold formula strings**, some referencing other
  constants (`$PSS * 4`) — a dependency graph, not a flat list.
- Values carry **period suffixes** (`#m #y #q #w #d #l #s #c`) with fixed conversion
  factors (yearly ÷12, weekly ×4.34, daily ×30.5, labour day ×21.73…).

⇒ `value_pct` scoring must compare **normalised annualised values** (evaluate formulas,
resolve constant refs, apply period conversion) — never raw strings. A correct legal
answer can differ from the stored value for representation reasons alone.

### 3. Not every "policy" parameter is derivable from legislation

The classifier marked all 702 as `policy`, but the set mixes provenance classes:

| Class | FR examples | Can a legislation RAG answer it? |
|---|---|---|
| Statutory value | SMIC, RSA base, tax thresholds | yes — the core use case |
| Admin statistic | `$mc_yse_amt` (avg Covid self-employed compensation, "from official statistics") | no — needs admin publications |
| Behavioural calibration | `$bsa00_BTA_rate` (RSA 20 % non-take-up) | no — national-team judgment |
| Uprating index | Annex 1 factors (HICP, AMECO, INSEE series) | no — statistical sources |

⇒ the golden set needs a **source-class field**, and `not_found` /
`national_team_source` routing traps; scoring a RAG on non-legislative parameters
measures nothing.

### 4. Metadata quality is too poor to key on

`unit` is wrong for rates (stored as `currency`), labels are often maintenance notes
("FYA: annual increase takes place in July 2022…") or empty, `description` is empty,
classification is a single un-reviewed Haiku pass. Key everything on `model_target`;
treat labels as hints only.

### 5. Provenance slots are empty — that is the job, and the baseline is zero

`references`, `official_journal_date`, `legal_status` are empty on **all** value rows;
`review_status` is `pending` everywhere. There is no existing citation ground truth to
compare against — accepted citations for golden cases must be curated by hand (or from
the country report), which is exactly what `build-dataset` + human verification does.

### 6. Temporal coverage is uneven

Only ~183/702 FR parameters have a 2025 value; 231 series are closed (abolished
instruments like PPE, hard-dated excises); PAJE keeps three parallel cohort-split
parameter sets ending in different years. ⇒ include **unchanged** and **dead-parameter
abstention** cases, and don't read "no 2025 row" as "needs update" — it may be dormant
by design.

### 7. The country report is strong but not infallible ground truth

The Y16 FR report contradicts itself at least once (Table 2.3 SMIC/PSS uprating
percentages vs. narrative). CR-sourced golden values should be cross-checked against a
second source before `verified: true` — and per-instrument "EUROMOD modelling" caveats
(non-take-up adjustments, n-2 income assumptions, receipt-restricted simulation) explain
why a legally-correct value can still be "wrong" for the model.

### Consequences already reflected in this pipeline's design

- deterministic value scoring with tolerance + normalisation (no string match):
  `scoring.normalise_value` evaluates raw EUROMOD strings — FYA weighted averages
  (`(1766.92*10+1801.80*2)/12#m`), `$const` cross-references (`$PSS * 4`, resolved
  recursively against a constants map the runner builds from the run's parameter
  files and `build-openfisca-dataset` builds from the params DB), and period
  suffixes (`#m #y #q #w #d #l #s #c`, converted to the monthly basis when the two
  sides state different periods). The relative tolerance is 1e-6 — deliberately
  below the ~9e-5 of the FR 2025 barème's 1-€ erratum, so that discrepancy still
  scores as a difference. Values normalisation cannot read fall back to strict
  equality, never a guessed match; the OpenFisca drafter likewise refuses to draft
  a routing when EUROMOD holds an FYA average that differs from the point value
  (ambiguous by convention — set an explicit `routing:` on the selection entry);
- routing classes include `not_found` and `national_team_source`;
- human verification gate before a case enters the frozen set;
- per-case NULL KPIs so abstention cases don't pollute `value_pct`.

Still open: a source-class stratum in the dataset builder.
