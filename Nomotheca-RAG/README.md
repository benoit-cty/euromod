# Nomotheca-RAG

Legislation database and archive-first ingester (project codename **Nomotheca**, ingest codename **Nomosync**).

| Document | What it covers |
|---|---|
| [RAG_architecture_and_implementation.md](RAG_architecture_and_implementation.md) | The delivered Activity 2 report: strategy (§2.1 says why the corpus is filled on demand), data model, retrieval, measurements |
| [11_database-model.md](11_database-model.md) | The schema, table by table |
| [12_ingestion-architecture.md](12_ingestion-architecture.md) | The shared core / country adapter split |
| [ingest/README.md](ingest/README.md) | The ingest package: commands, embeddings, translation |
| [CLAUDE.md](CLAUDE.md) | The rules to keep when changing the ingester |
| [EU_sources_survey.md](EU_sources_survey.md) | Sources of the member states not yet ingested |

## Start the stack

From the repo root:

```sh
make up-gpu      # or: make up-cpu  (Postgres, pgAdmin, Phoenix, SearXNG and the worker)
```

`make up*` also runs `make upgrade`, which applies the migrations under `db/migrations/` that the database lacks. A fresh volume gets `db/schema.sql` and `db/seed.sql` (reference rows only); the small demo corpus is the opt-in `db/demo.sql`.

- pgAdmin: http://localhost:5050
- Phoenix (LLM traces): http://localhost:6006

## Ingest

Ingests are normally `ingest` jobs run by the worker (the review application's *Add sources* tab, the scout, the MCP server's `add_source`). A developer can run the same commands by hand:

```sh
cd Nomotheca-RAG/ingest
export EUROMOD_DATABASE_URL=postgresql://jrc:jrc@localhost:5434/legislation   # or pass -d on each command
uv run python -m nomotheca_ingest.cli tui                                  # interactive monitor
uv run python -m nomotheca_ingest.cli instrument fr JORFTEXT000051168007   # one act; same command for every country
uv run python -m nomotheca_ingest.cli instrument lt TAR.C677663D2202
uv run python -m nomotheca_ingest.cli country-report fr ../country_reports/Y16_CR_FR.md
```

After an ingest, embed and translate through the worker: `make embed`, `make translate` (or `nomergon submit embed --wait`).

## Country coverage

Eight adapters are registered in `ingest/src/nomotheca_ingest/countries/registry.py`. The five pilot countries (FR, ES, IE, LT, NL) also have EUROMOD parameters, golden cases and benchmarks; Estonia, Finland and Italy have a corpus adapter only. Belgium is a seed row without an adapter; Slovenia is a study.

| Country | Adapter | Sources (`sources.code`) | Sources analysis |
|---|---|---|---|
| FR | `countries/fr/` | `FR-LEGI`: DILA LEGI/JORF JSON from the Tricoteuses mirror, by id. `FR-KALI`: collective agreements from the DILA KALI dumps | [France_sources_analysis.md](France_sources_analysis.md) |
| ES | `countries/es/` | `ES-BOE`: BOE consolidated-legislation API (State and autonomous-community acts), with the daily-gazette XML as fallback | [Spain_sources_analysis.md](Spain_sources_analysis.md) |
| IE | `countries/ie/` | `IE-EISB`: acts as enacted (XML), statutory instruments and the Legislation Directory. `IE-LRC`: Revised Acts. `IE-OIREACHTAS`: the act index | [Ireland_sources_analysis.md](Ireland_sources_analysis.md) |
| LT | `countries/lt/` | `LT-TAR`: data.gov.lt Spinta API over TAR (`Dokumentas` + `Suvestine` dated consolidations) | [Lithuania_sources_analysis.md](Lithuania_sources_analysis.md) |
| NL | `countries/nl/` | `NL-BWB`: the BWB XML repository. `NL-STCRT`: the Staatscourant as published | [Netherlands_sources_analysis.md](Netherlands_sources_analysis.md) |
| EE | `countries/ee/` | `EE-RT`: Riigi Teataja | [Estonia_sources_analysis.md](Estonia_sources_analysis.md) |
| FI | `countries/fi/` | `FI-FINLEX`: Finlex open data | [Finland_sources_analysis.md](Finland_sources_analysis.md) |
| IT | `countries/it/` | `IT-NORMATTIVA`: Normattiva open data | [Italy_sources_analysis.md](Italy_sources_analysis.md) |
| SI | — | study only | [Slovenia_sources_analysis.md](Slovenia_sources_analysis.md) |

**Adding a country** is an adapter under `ingest/src/nomotheca_ingest/countries/<cc>/` plus a registry entry; core does not change. The step-by-step process (source analysis, seed rows, adapter, tests, end-to-end check, with the known traps) is the [`add-country` skill](../.claude/skills/add-country/SKILL.md).

## Tests

```sh
cd Nomotheca-RAG/ingest
uv run pytest            # all
uv run pytest -k lt      # one country's parser/fetcher tests
```
