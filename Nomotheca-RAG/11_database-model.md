# Legislation database — model, full-text search and vector search

*The PostgreSQL legislation store behind the RAG. The source of truth is [`db/schema.sql`](db/schema.sql) with the numbered migrations in [`db/migrations/`](db/migrations/); this document explains the model. Why the corpus is filled on demand and not crawled up front is in [RAG_architecture_and_implementation.md](RAG_architecture_and_implementation.md) §2.1.*

---

## 1. Scope and boundaries

**In these tables:** legislation and the documents treated like it — instruments, their hierarchical units, dated versions, language texts, retrieval chunks, embeddings, and the provenance of every fetch.

**Not in these tables:** policy parameters. They live in the `params` schema of the same database (`Nomoscope-agentic-workflow/pipeline/db/params_schema.sql`), as do the review queue and the decisions; evaluation data lives in `eval`, jobs in `ops`. The link is by reference, one way: a citation carries `jrc_database_id = chunks.id`, with character offsets into `unit_texts.content`.

Two rules the database enforces:

1. **Identifiers are permanent.** UUIDs are never reissued; a renumbered article is a new unit, not a mutated one.
2. **No text without an origin.** `legal_unit_versions.fetch_snapshot_id` is `NOT NULL`.

**In the schema but unused.** `resolve_rag_uri()` resolves `rag://chunk/{uuid}`, `rag://version/{uuid}`, `rag://unit/{uuid}` and `rag://unit/{uuid}@YYYY-MM-DD`, and `citation_registry` was meant to record which parameters cite which version. No code writes `citation_registry` and no code produces a `rag://` URI: citations travel as chunk UUIDs. Both are kept as the documented contract with the parameter JSON format (migration 0007 says so); "which parameters depend on this article" is answered today from the `params` schema's proposal references.

## 2. Entity model

```
jurisdictions ──< sources ──< fetch_runs ──< fetch_snapshots     (append-only provenance)
   (parent_id)                                     │
      └──< instruments ──< legal_units ──< legal_unit_versions ──< unit_texts ──< chunks ──< embeddings
            (source_trust_class)  (ltree tree)  (daterange validity)  (per language)        (chunk × model)
                └──< instrument_relations   (amends, repeals, implements, codifies, …; to an instrument or a unit)

lang_fts_config     (language → text-search configuration)
embedding_models    (model registry)
schema_migrations   (which numbered migrations this database has)
citation_registry   (unused, see §1)
```

The three-level split is the core idea:

| Level | Table | Answers | Identity rule |
|---|---|---|---|
| Structure | `legal_units` | "Article 197 CGI" as a timeless slot | Never mutated; renumbering = new row |
| Time | `legal_unit_versions` | "what did it say between 2024-01-01 and 2025-01-01?" | `daterange` validity; a **GiST exclusion constraint** (`legal_unit_versions_no_overlap`) forbids overlapping versions of one unit |
| Language | `unit_texts` | "…in French / Dutch / machine-translated English?" | One row per version × language × authenticity; `source_lang` records the language a translation was rendered from |

Point-in-time is a filter: `WHERE validity @> :as_of::date`. The exclusion constraint is the load-bearing integrity rule: two contradictory versions for the same date cannot be inserted; superseding a version means shrinking the old row's range in the same transaction (the loader's `_chain_versions`). `version_status` is one of `in_force`, `repealed`, `not_yet_in_force`, `suspended`, `unknown`.

### 2.1 Jurisdictions and regions

`jurisdictions.parent_id` makes a region a child of its country: Spain's autonomous communities are `ES-AR`, `ES-CN`, … under `ES` (migration 0002, ADR 0003). `jurisdiction_tree(code)` returns a country with its children. Evidence retrieval passes an explicit scope — `[country]` for a national parameter, `[country, region]` for a regional one — never the whole tree.

### 2.2 Instruments and their trust class

`instruments.instrument_type` is a free per-country vocabulary (`code`, `loi`, `wet`, `act`, `statutory_instrument`, `ley`, `istatymas`, `collective_agreement`, `country_report`, …). What a text may be used for is a separate column, `source_trust_class` (migration 0001, ADR 0001):

| Class | What | Use |
|---|---|---|
| `evidence` | Legislation, statute-level acts, collective agreements (ADR 0006) | Citable |
| `guidance` | Circulars, doctrine | Citable, shown as guidance on every proposal |
| `context` | EUROMOD Country Reports | Never citable; excluded from evidence retrieval |

Retrieval filters on the class, never on an `instrument_type` string. The norm level of an instrument (statute, government regulation, ministerial order, …) and its maker are in `instruments.metadata` (ADR 0007).

### 2.3 Relations

`instrument_relations` links an instrument to another instrument (`to_instrument_id`), to one provision (`to_unit_id`) or, when the target is not held, to its text (`to_ref_text`). `relation_type` is one of `amends`, `repeals`, `inserts`, `renumbers`, `corrects`, `codifies`, `implements`, `cites`; `effective_date` is the day the relation takes effect. Uses today (Ireland; the other parsers emit none yet):

- `implements`: a statutory instrument to the section it is made under. Retrieval follows it down from a retrieved parent provision.
- `codifies`: a Revised Act to the Act it restates.
- `repeals` / `amends` / `inserts` from the eISB Legislation Directory. `core/status.py` applies a dated repeal by closing the versions still running; an amendment puts the amending text in view. Nothing is closed by a relation without a date.

Point-in-time answers still come from validity ranges, not from walking relations.

### 2.4 How each country's reality is absorbed

| Country | Peculiarity | Where it lands |
|---|---|---|
| FR | LEGI consolidations with native dates, `LEGIARTI…` version ids, ELI; KALI collective agreements | `source_version_id`, `eli`, two sources (`FR-LEGI`, `FR-KALI`) |
| NL | No ELI; BWB identifiers; two time axes (validity and knowledge) | `national_id` (nothing assumes ELI exists); the adapter picks the current-knowledge version |
| LT | No built-in PostgreSQL stemmer | `lang_fts_config` maps `lt` to a `simple`-based config |
| ES | Autonomous communities | Child jurisdictions (§2.1) |
| IE | Acts and sections, statutory instruments; acts as enacted | Free `unit_type` vocabulary; relations (§2.3) |
| EE, FI, IT | Estonian has no stemmer; Finnish statutes are authentic in Swedish too | `fts_et` (`simple`), `fts_fi`, `fts_sv`, `fts_it` (migration 0011) |
| BE (seed row only) | Texts authentic in several languages at once | `unit_texts.authenticity`: a version may carry several `authentic` rows |

Hierarchy depth varies (code → livre → titre → chapitre → article vs act → part → section). `legal_units` uses a self-referencing `parent_id` plus an `ltree path` (`liv_1.art_197`): any depth, no fixed columns, indexed subtree queries. `is_container` marks headings that carry no text.

### 2.5 Provenance

Every fetch is a `fetch_runs` row (`trigger`: `cache_miss`, `refresh`, `bulk_seed`, `eval_freeze`, `manual`) with its `fetch_snapshots`: URL, HTTP status, retrieval time, sha256, and the raw payload inline (`raw_content`) or an object-store reference (`storage_ref`; no deployment uses one yet). Snapshots are append-only and deduplicated by content hash. `fetch_snapshots.metadata.source_ref` stores the reference the snapshot was fetched for, which is what lets `cli reparse` replay an archive after a parser change.

`fetch_runs.frozen_label` exists to mark the snapshot set an evaluation ran against. The evaluation does not use it: it freezes its case list in `eval.run_cases`.

### 2.6 Original language and English side by side

A version can carry any number of `unit_texts` rows, one per `(lang, authenticity)`:

- `lang`: the language of this row's content, a key of `lang_fts_config`.
- `authenticity`: `authentic` (the original legal text), `official_translation`, or `machine_translation` (produced by a `translate` job, for retrieval and display).
- `source_lang`: the language this row was translated from; `NULL` on `authentic` rows, required on every translation.
- `translation_of`: the source `unit_texts` row when it is in this database; a trigger (`unit_texts_check_source_lang`) checks that `source_lang` matches it.
- `mt_engine` says which model produced a machine translation, and `metadata.source_content_hash` (migration 0006) which state of the source it translates, so a changed original is re-translated.

`chunks` and `embeddings` are built per `unit_text_id`, so each language variant has its own chunks and vectors. A proposal's `supporting_extract` is checked against the authentic text.

### 2.7 JSONB discipline

Typed columns for anything filtered, joined, constrained, or part of the retrieval contract (`validity`, `lang`, `authenticity`, `source_trust_class`, identifiers, the provenance key). `metadata jsonb` on every entity for what one country needs and nobody queries relationally yet. A field that shows up in a third country's adapter becomes a column in a migration.

## 3. Full-text search

- **One GIN index serves all languages.** Each text and chunk row stores its own `search_config regconfig`; the `tsv` column is `GENERATED` from it. Queries pass the config of the query language.
- **Configs with `unaccent`:** `fts_fr`, `fts_nl`, `fts_es`, `fts_de`, `fts_en`, `fts_fi`, `fts_sv`, `fts_it` on the built-in stemmers; `fts_lt`, `fts_ga`, `fts_et` on `simple` (exact-form matching, acceptable for statute language). Upgrading one means attaching a hunspell dictionary and updating its `lang_fts_config` row.
- **Weighted chunks:** `context_header` ("Code général des impôts > Art. 197 (vig. 2024-01-01)") at weight A, body at B.
- **OR of terms.** A framed query is long and often bilingual, and `websearch_to_tsquery` ANDs every term. `fts_or_query()` ORs the distinct words and lets `ts_rank_cd` surface the chunks matching most of them.
- **`pg_trgm`** GIN indexes on `legal_units.citation`, `instruments.national_id` and `instruments.title_search` serve tolerant citation lookup ("CGI art 197", "TCA 1997 s.15", "LEGIARTI000038836775").
- Cross-lingual lexical search is not attempted: an English query matches machine-translated English chunks lexically; the original language is the vector leg's job.

## 4. Embeddings and vector search

- **A model registry.** `embeddings` is keyed `(chunk_id, model_id)`. The list of models is `nomotheca_ingest/core/embedding_models.py` (1 = BGE-M3, the default; 2 = Qwen3-Embedding-0.6B; 5 = Arctic-Embed-L v2; …; 99 is the in-SQL placeholder of the demo corpus), mirrored in the `embedding_models` table.
- **One column, one index per model.** Every vector is a `halfvec(1024)`: a model with a larger native dimension is Matryoshka-truncated, a smaller one zero-padded. Each model has its own partial HNSW index (`halfvec_cosine_ops`; migration 0005 creates one for every registered model).
- **A query is encoded by the model that embedded the corpus**, with that model's query prompt.
- **What is embedded:** `context_header + "\n" + content`, for the original-language chunks and for the machine-translated English ones.
- **Freshness.** The FTS `tsv` is a generated column, so a fetched row is searchable by keyword at once; vectors follow with an `embed` job, which embeds exactly the chunks lacking a vector for the model. `embeddings.input_hash` detects stale vectors.

## 5. Retrieval

Hybrid search is one SQL function, `search_chunks()` (migration 0004), called by the workflow (`retrieval.hybrid_search`), the evaluation, the review application, the RAG chat and the MCP server:

1. `live_version`: the version in force at `p_as_of`, one per unit, within the jurisdiction scope and languages asked for, excluding the `context` class unless `p_include_context`.
2. The FTS leg (top `p_candidates`, default 50) and the vector leg (same) over those candidates. The vector leg ranks inside a window function over the filtered set, never by `ORDER BY embedding <=> q` beside filters, which would walk the HNSW index over the whole corpus and filter afterwards.
3. Fusion by Reciprocal Rank Fusion (k = 60), with a guaranteed slot for the vector top 3. `p_fts_weight` (migration 0012, default 1.0) scales the keyword term: the workflow passes 0.5, a person typing exact words in the review application or through the MCP server keeps 1.0.

`p_qvec NULL` gives FTS only; `p_use_fts false` gives vector only.

Around that function the workflow adds its own legs (the article named by last year's citation, cross-references, delegated instruments, the figure EUROMOD holds); see `Nomoscope-agentic-workflow/CLAUDE.md`. On a miss, the scout looks for the act on the official portal and submits an `ingest` job; the worker ingests and embeds it, and retrieval runs again.

## 6. Adding a country

Rows, not DDL: one `jurisdictions` row, one or two `sources` rows, possibly a `lang_fts_config` row with its text-search configuration, in a numbered migration (0011 added Estonia, Finland and Italy) and in `seed.sql`. Then the adapter ([12_ingestion-architecture.md](12_ingestion-architecture.md), the `add-country` skill). Nothing in the schema assumes ELI exists, one original language, or a particular hierarchy.

## 7. Schema changes and the demo corpus

- A fresh volume gets `schema.sql` and `seed.sql` (reference rows only: jurisdictions, sources, languages, the model registry) and starts with every migration recorded in `schema_migrations`.
- An existing database is brought up to date by `make upgrade` (run by `make up*`), which applies the migrations not yet recorded. A schema change is a new numbered migration, with the same change made in `schema.sql`.
- The small demo corpus is opt-in: `db/demo.sql`, then `db/demo_queries.sql` (point-in-time on two versions of CGI art. 197, citation lookup, French FTS, Belgium's two authentic texts, vector top-k, hybrid RRF, `rag://` resolution, the provenance chain, ltree subtrees, and a commented insert that must fail on the no-overlap constraint). Its vectors use the placeholder model 99.

```bash
# from the repo root
make up-cpu                                  # or up-gpu
podman exec -i nomotheca-legislation-db psql -U jrc -d legislation < Nomotheca-RAG/db/demo.sql
podman exec -i nomotheca-legislation-db psql -U jrc -d legislation < Nomotheca-RAG/db/demo_queries.sql
```

## 8. Open points

1. Object storage for large PDF snapshots (`storage_ref`): unused; every snapshot is inline.
2. Hunspell dictionaries for `lt`, `ga`, `et`: not installed; the vector leg carries those languages.
3. `citation_registry` and `rag://`: keep as a contract or drop (§1).
