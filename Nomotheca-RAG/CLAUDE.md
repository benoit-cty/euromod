# Nomotheca-RAG (legislation DB + ingest)

Loaded when working under `Nomotheca-RAG/`. These rules complete the repo-root [CLAUDE.md](../CLAUDE.md), which keeps the cross-cutting constraints; paths in backticks are relative to the repo root. The history behind each country rule (what broke, when, how many rows) is in the "As built" section of that country's `Nomotheca-RAG/<Country>_sources_analysis.md`.

## Source quirks the adapters handle

**Lithuania** (`countries/lt/`)
- TAR never consolidates a never-amended act. When the consolidation index is empty, the adapter parses the `Dokumentas` row's own text as a `<id>/orig` version (the annual social-fund budget laws).
- An act with no `straipsnis` — a Government resolution (nutarimas) or a ministerial order (įsakymas), where the year's MMA, BSI, VRP, MVPD are set — is split into its numbered points, cited «2024 m. rugpjūčio 28 d. nutarimas Nr. 709 1 punktas» and keyed by `dokumento_id`.

**Spain** (`countries/es/`)
- BOE's consolidated API has only the acts BOE consolidated. For the others (the yearly cotización orders, e.g. Orden ESS/55/2018) it answers 404, and the adapter falls back to the daily-gazette XML (`/diario_boe/xml.php?id=`, `diario.py`): the act as published, one version per article from its `fecha_vigencia`.
- BOE marks a repealed act with `estatus_derogacion` S and `fecha_derogacion`, but adds no closing version to its blocks. The consolidated parser ends every version still running on that date, status `repealed`, with the repealing act («, por …» in `<posteriores>`) in `amendment_note.derogacion` (`consolidated._whole_act_repeal`; the loader merges a re-fetched note over the held one). BOE's «Norma derogada, con efectos de …» note stays open as a signpost.
- The same API serves the autonomous communities' consolidated texts under their own gazette ids (`BOA-d-2005-90006`, `BOCM-m-…`, `DOGV-r-…`, `BOCL-h-…`: the regional income-tax scales). The adapter and the scout's id pattern accept them, not only `BOE-A-…`.

**Ireland** (`countries/ie/`)
- eISB serves acts as enacted only. The adapter also reads the Law Reform Commission's Revised Acts (source `IE-LRC`, `cli instrument ie 2005/act/26/revised`, `revised.py`): one HTML page per act, current state only, filed as its own instrument «Social Welfare Consolidation Act 2005 (Revised)». Each section starts at its latest commenced F-note date («Substituted (31.12.2025 to 7.01.2026)» → 7 January 2026), so a 2026 rate table is never offered as the 2025 one. The Taxes Consolidation Act 1997 is not published there, and a new revision needs a refetch. A revised Act records `codifies` to the Act it restates.
- Statutory instruments are read as made from eISB's print page (`cli instrument ie 2007/si/142`, `si.py`, `instrument_type='statutory_instrument'`). There is no XML and no structure markup: the text is cut after the enacting words on the regulations' own numbering 1., 2., 3. … and on a centred «SCHEDULE n»; the explanatory note and signature are left out. The amounts an Act leaves «as may be prescribed» live there.
- What an S.I. says before its provisions is kept (ADR 0007, `enabling.py`):
  - its maker (`metadata.made_by`), hence `metadata.norm_level`: a Minister's or the Revenue Commissioners' S.I. is a ministerial order, the Government's a government regulation;
  - the term its provisions go by, read from its own words («In this article»; quoted inserted text and «article 90 of the Principal Regulations» do not count). The citation uses it («…, art. 90») while the identity stays `<si>/reg_<n>`; the loader renames a held unit in place;
  - its enabling words, one `implements` relation per parent section (`to_unit` `2005/act/26/section/290`, dated from the S.I.'s commencement). «(as amended by …)» names an amender, not a parent. An Act named by title alone is looked up by title when loaded (`to_title` + `to_provision`).
- A later amendment or revocation is NOT marked on the older S.I. (`amendment_note.as_made`). The eISB Legislation Directory states both (`directory.py`: one page per 50 S.I.s of a year, `isbc/si2011_651-700`, archived like any snapshot, parsed to `repeals`/`amends`/`inserts` relations only), and `core/status.py` applies them by date:
  - a repeal ends every version still running on the day it takes effect — the date the page states («Revoked on 31 January 2026»), else the repealer's commencement, the repealer ingested first if missing — and never without a date;
  - an amendment is recorded as a relation to the article it names (`to_unit_id`), which `nomoscope_workflow.amendments` puts in view before its text match.
- `cli status ie` applies the directory to every held S.I.; every Irish S.I. ingest also reads its own directory page (`run_database_ingest`, best effort: the directory lags the newest S.I.s).

**Netherlands** (`countries/nl/`)
- BWB keeps the base figure an act was written with and prints the amount an indexation regeling put in force as an editors' note. The parser keeps it as `[Red: per 1 januari 2025: € 14,06]`.
- Each `<bijlage>` is loaded as a unit («Besluit kinderopvangtoeslag, bijlage I»); annexes over 120 000 characters are registers and are skipped.
- The toestanden of 1 January AND 1 July are sampled (`POLICY_DATES`), since WML, AKW, Participatiewet, AOW and Anw amounts change on both. EUROMOD NL holds the January amount, so those parameters are curated `start_of_year`.
- What a Minister only announces is not in BWB. The adapter also reads the Staatscourant as published (source `NL-STCRT`, `cli instrument nl stcrt-2024-39288`, `staatscourant.py`):
  - the half-yearly «Mededeling … gewijzigde bedragen» is cut into its lettered sections («Stcrt. 2024, 39288, C Algemene Ouderdomswet»), each repeating the notice's «met ingang van 1 januari 2025» sentence; a regulation is cut into its articles and annexes;
  - the «Toelichting» is filed as a second instrument `<id>/toelichting` of class `guidance`;
  - only `<regeling>` and `<circulaire>` bodies are read, and a later notice does NOT close an older one (`amendment_note.as_published`);
  - the scout accepts `stcrt-…` ids from officielebekendmakingen.nl.
- BWB publishes some statutory formulas as PNG images (Participatiewet art. 22a); the parser renders them as `[formule als afbeelding: …]`.
- BWB withdraws a toestand by marking its item `_deleted="true"` in the manifest while serving the URL as a 301 to itself; `select_toestanden` skips those.

**France** (`countries/fr/`)
- The parser keeps Legifrance's NOTA application note («applicables à l'imposition des revenus de l'année 2025») as a trailing `NOTA :` paragraph: that is where a consolidated article says which income year it applies to.
- An id the DILA mirror answers 404 fails as such, not as a JSONDecodeError.

## Reparse, rechunk, loader

- Every snapshot stores the `SourceRef` it was fetched for (`fetch_snapshots.metadata.source_ref`), so `cli reparse <CC> --url-like …` replays any country's archive through parser and loader without refetching. Snapshots archived before 16 Nov 2026 are replayable for FR and ES only (their URLs carry the id); refetch the others.
- A failed fetch (non-2xx, e.g. BOE's 779 «La información solicitada no existe» envelopes) is skipped, not parsed.
- Changed texts leave stale vectors: follow a reparse or rechunk with an `embed` job.
- `cli rechunk [CC]` re-chunks stored texts whose chunks stop short of their content, with no fetch and no parse.
- An empty text gets no chunk (a (0, 0) chunk breaks `chunks_check` and fails the whole act).
- A closed version ends where an already-loaded later version of the unit begins (`loader._chain_versions`); otherwise `legal_unit_versions_no_overlap` fails the act (a KALI 2019–2023 text over a 2022 amendment).
- A re-loaded text keeps all its chunks. Texts loaded between 1 Sep and 3 Nov 2026 could lack their last chunk; `cli rechunk` repairs them.

## Contributed documents: section parsing, editions, PDF fetching

- In a `numbered` document a heading must start with a letter after its number (a table row «19 212,03 € 1 601 €» is not section 19), and the numbered paragraph stays in its unit's content.
- A bare count with almost no body before a sibling heading is a table row, not a heading (`documents.drop_table_rows`).
- Bare numbers that start over are footnotes: only a first run reaching 2 numbers sections.
- A numbered section opens on the headings above it (`documents._section_units`): «I - …», «II - …» in sequence before any numbered section are parts; «2 - LE COMPLÉMENT FAMILIAL» is a heading; a heading with no text before its first sub-heading gets no unit text and is carried by its sub-sections; a section under a part is cited «§II - 1.1 …» (an instruction may number its Mayotte part from 1 again).
- Every unit's citation is unique: the loader matches units by citation. A column header repeated over several tables is a table row, as is any section numbered 0.
- Dated editions of one publication are chained (`contributed/series.py`, run after every contributed load and reparse): a BOFiP edition ends where the next edition held begins. The latest edition held stays open even when the law has moved on.
- After a parser change, `cli reparse-documents [-j CC] [--title-like …]` rebuilds contributed documents from their stored snapshot (units replaced, instrument and declaration kept), then an `embed` job.
- A contributed `.pdf` URL that answers httpx with an HTML page is retried once in headless Firefox (`contributed.fetch_in_browser`, optional `browser` extra; the worker image installs Firefox). A page that wants a human is left to the human. When no browser gets the PDF the ingest is refused, never fed the HTML page.
- A scanned PDF has no text layer and there is no OCR: contribute a Markdown transcription instead.

## Embeddings

- **Embeddings on the target workstation (Intel Ultra 7 265H) prefer OpenVINO over ONNX** on the local CPU path. On the NVIDIA box (GTX 1080 Ti) OpenVINO is not an option — its GPU plugin is Intel-only — so that machine runs `--backend torch` on CUDA from a separate environment (`UV_PROJECT_ENVIRONMENT=$PWD/.venv-cuda uv sync --package nomotheca-legislation-ingest --extra embeddings-cuda` from `Nomotheca-RAG/ingest` — an absolute path, since in the workspace a relative one resolves from the repo root; cu126 wheels because Pascal is sm_61, fp32 because Pascal fp16 is 1/64 rate). The workspace `.venv` stays CPU+OpenVINO. BGE-M3 with the `fix_mistral_regex` flag is a known breakage — leave it off (details in [Nomotheca-RAG/ingest/README.md](../Nomotheca-RAG/ingest/README.md)).
- **The embedding model is a registry id, and a query must be encoded by the model that embedded the corpus.** `nomotheca_ingest/core/embedding_models.py` is the one list (1 = BGE-M3, the default; 2 = Qwen3-Embedding-0.6B, 5 = Arctic-Embed-L v2, …; 99 stays the in-SQL placeholder). Each model's vectors live under its own `embeddings.model_id` in the one `halfvec(1024)` column (Matryoshka truncation above 1024, zero-padding below), and its query prompt lives there too: `SentenceTransformerBackend.encode_queries` applies it; `query_encoder.encode(query, url, model_id)` and the worker's encode lane (`model_id` in the payload) route to it.
- Compare models with `embeddings build --model <key> --authentic-only --in-force-on …`, then `nomokrisis-eval build-embedding-cases` (golden cases → retrieval cases with the `frame` step's own query, `pipeline.frame_query`), `run-embeddings --embedding-model-id N`, `compare-embeddings`.
- A vector query that orders by `embedding <=> q` next to filters walks the HNSW index and filters the 40 global nearest afterwards (2 rows out of 15 for LT): rank inside a window function or by a computed score.
- Hybrid search is one SQL function, `search_chunks()` (`Nomotheca-RAG/db/schema.sql`, migration 0004): the workflow's `retrieval.hybrid_search`, the eval's `vector_search` (FTS leg off), the review UI's and RAG chat's `db::search::search` and the MCP server all call it — live version, trust class, OR-of-terms FTS, RRF plus the vector top-3 slot in one place.
- Its `p_fts_weight` (migration 0012, default 1.0) scales the keyword leg's RRF term. The workflow passes 0.5 (`retrieval.FTS_WEIGHT`: `ts_rank_cd` has no IDF, and on 92 retrieval cases the right article reached the top 15 for 59% of cases at full weight, 70% at half). The review UI and the MCP server keep 1.0 for a person typing exact words; the RAG chat and the retrieval eval's hybrid go through `hybrid_search` and get 0.5.
