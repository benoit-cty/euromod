# Ingestion architecture — shared core, country adapters

*Companion to [`11_database-model.md`](11_database-model.md) (the target schema). How the Python ingester is structured so that a new country is an adapter, not a rewrite. Eight adapters exist (FR, ES, IE, LT, NL, EE, FI, IT); the rules they must keep are in [CLAUDE.md](CLAUDE.md), the process for adding one in the [`add-country` skill](../.claude/skills/add-country/SKILL.md).*

---

## 1. A targeted, archive-first ingester (library first, CLI second)

Three decisions frame everything:

1. **Worklist-driven, not crawl-driven.** No portal is spidered. A run starts from explicit identifiers (a JORF text id, a `LEGIARTI` id, a BWB id, a citation and a date) and expands them through known structural links (a text to its sections and articles, a manifest to its dated versions). Volume stays small, and `httpx` is the right size: no crawl framework.
2. **Library first.** One article must be ingestible on a cache miss with the code a bulk seed uses. The package exposes `ingest_citation(jurisdiction, citation, as_of)` and `ingest_instrument(jurisdiction, national_id)` (`core/pipeline.py`); the CLI is a thin caller (`python -m nomotheca_ingest.cli instrument fr JORFTEXT000051168007`), and so is every `ingest` job the worker runs for the review application, the scout or the MCP server. Same path, different `fetch_runs.trigger` (`manual`, `cache_miss`, `bulk_seed`, …).
3. **Archive-first.** The HTTP response is written to `fetch_snapshots` before parsing; parsing reads the archived bytes, never the network. A parser bug is then a `reparse` of stored snapshots, not a refetch, and snapshots serve as parser test fixtures.

## 2. Package layout: the shared/adapter boundary

```
ingest/
  pyproject.toml                      # package: nomotheca-legislation-ingest
  src/nomotheca_ingest/
    core/                             # country-agnostic
      ir.py            # pydantic intermediate representation (§3), norm levels, contributed kinds
      snapshots.py     # SnapshotClient: an archiving GET (sha256, redirects, UA, timeout, optional
                       #   headers). No retries, no rate limiting: politeness, auth and anti-bot
                       #   handling belong in each country's fetcher.
      loader.py        # the ONLY module that writes legislation tables (§4)
      chunker.py       # unit text → chunks (context_header, splitting, offsets)
      pipeline.py      # resolve → fetch → parse → load, worklist expansion
      db.py            # fetch_runs lifecycle + snapshot store
      reparse.py       # replay stored snapshots through parser and loader
      status.py        # apply dated repeals and amendments stated by a register (IE)
      canary.py        # check each adapter's freshness canaries against the corpus (§5)
      routing.py       # recognise a pasted URL: an official portal's act, or a document
      documents.py     # cut a contributed document into sections
      contributed/     # contributed documents: kinds, fetch (httpx, then a browser), ingest, editions
      extract.py       # text from PDF / HTML / Markdown
      browser.py       # optional headless browser (the `browser` extra)
      country_reports.py   # the non-legislative corpus (EUROMOD Country Reports, class `context`)
      embeddings.py, embedding_models.py, embedding_backend.py, rerankers.py   # vector build, model registry
      translate.py     # machine translation to English
      text.py, progress.py, errors.py
    countries/
      base.py          # CountryAdapter protocol, BaseAdapter defaults, UrlSource (§3)
      registry.py      # {"FR": FrAdapter, …}; get_adapter() instantiates with zero args
      fr/              # every country has adapter.py, resolver.py, fetcher.py, parser.py
        adapter.py     # wires the pieces; jurisdiction, default_source_code, url_source, contributed_kinds
        resolver.py    # DILA ids, Légifrance ELI URLs and NORs → fetchable ids; canary_facts()
        fetcher.py     # DILA JSON by id from the Tricoteuses mirror
        kali.py        # collective agreements from the DILA KALI dumps
        parser.py      # DILA JSON → IR: pure functions, no I/O
      es/ ie/ lt/ nl/ ee/ fi/ it/      # same shape, plus what the source needs (es/diario.py, ie/si.py, nl/staatscourant.py, …)
    cli/               # typer entry points: ingest.py (acts, documents, reparse, status, canary), batch.py (embeddings, translation)
    tui.py             # Textual ingestion monitor
  tests/               # parser/fetcher tests on inline real-payload excerpts
```

**The loader, chunker, snapshot store, canary runner and CLI do not change when a country is added.** A country contributes one `countries/{cc}/` subpackage, a registry entry, seed rows (`jurisdictions`, `sources`, maybe `lang_fts_config`), tests, and a canary fact. Everything a source does strangely (anti-bot protection, mandatory headers, XML vs JSON vs HTML) stays inside its adapter.

## 3. The adapter contract and the intermediate representation

*Resolve* (which document) and *fetch* (its bytes) are separate operations, often served by different sources. The protocol in `countries/base.py` encodes that, plus pure parsing:

```python
class CountryAdapter(Protocol):
    jurisdiction: str                     # 'FR'
    default_source_code: str              # 'FR-LEGI' — must match a sources.code row
    url_source: UrlSource | None          # how the official portal shows up in a pasted URL
    contributed_kinds: ContributedKinds   # the kinds a reviewer may state for a contributed document

    def resolve(self, ref: CitationRef, as_of: date) -> list[SourceRef]: ...
        # citation or national id (+ date) → exact fetchable ids; never returns text
    def fetch(self, ref: SourceRef, http: SnapshotClient) -> Snapshot: ...
        # id → raw bytes, archived through SnapshotClient
    def parse(self, snapshot_bytes: bytes, ref: SourceRef, snapshot: Snapshot) -> ParsedDoc: ...
        # pure function bytes → IR; no network, no database
    def expand(self, doc: ParsedDoc) -> list[WorkItem]: ...
        # follow-up work found in the document
    def source_code_for(self, national_id: str) -> str: ...
        # the sources.code an id is fetched from (FR: KALI ids are FR-KALI)
    def source_ref_from_url(self, url: str, source_code: str) -> SourceRef | None: ...
        # rebuild a SourceRef from an old snapshot's URL (FR, ES)
    def status_refs(self, national_ids: list[str]) -> list[SourceRef]: ...
        # pages of a register stating what later revoked or amended these acts (IE)
    def canary_facts(self) -> list[CanaryFact]: ...
        # known facts that tell a stale corpus from a current one (§5)
```

Adapters subclass `BaseAdapter`, which supplies the defaults: `default_source_code` = `<CC>-LEGI`, `source_code_for`, and an `expand()` that follows the parser's `child_refs` (a list of `{source_id, source_type, …}` dicts in `doc.metadata`), one work item per child. An adapter overrides what differs.

Contract details that carry load:

- **Adapters construct with zero args**: `registry.get_adapter` calls `adapter_type()`. Configuration goes in class attributes or the environment.
- **`default_source_code` is not cosmetic.** `pipeline.ingest_instrument` falls back to it when the caller passes no `--source-code`, and the scout never passes one. A country whose `sources.code` is not `<CC>-LEGI` (LT-TAR) must set it, or the ingest fails with `Unknown source code`.
- **`url_source` and `contributed_kinds` are how core knows a country without naming it.** `core/routing.py` reads `url_source` (domains, id pattern, URLs to refuse) to recognise a pasted URL. `contributed_kinds` lists the document kinds in the country's own words, each with a norm level; the trust class of a contributed document derives from the kind (ADR 0001), and an unnamed kind is guidance.
- **`InstrumentIR.jurisdiction` / `source_code` come from `ref`**, never hardcoded in the parser.
- **`InstrumentIR.title` is a `{lang: title}` dict**; the chunker's `context_header` picks the title in the text's language.
- **`UnitIR.path` must be ltree-safe** (letters, digits, underscore: `6-1` → `6_1`).
- **Emit a stable `national_id` and/or `citation` per unit, unique within the act.** The loader reconciles re-ingested units by them (§4).
- **Open-ended validity is `valid_to=None`.** A source that supplies closed contiguous ranges (LT) emits them as they are; for open-ended chains the loader closes the previous row (§4).
- **Relations** (`InstrumentRelationIR`: `implements`, `codifies`, `repeals`, `amends`, …) carry the date they take effect. Only the Irish parsers emit them today (ADR 0007).

`ParsedDoc` is the country-neutral IR: pydantic models mirroring the database entities (`InstrumentIR`, `UnitIR`, `VersionIR`, `TextIR`). Adapters produce IR; **only `core/loader.py` turns IR into SQL**. Every integrity rule is then implemented once.

What each resolver does is in the country's `<Country>_sources_analysis.md`, "As built". The French one resolves DILA ids, ELI URLs and NORs; it does not resolve a free-text citation (the SQL resolver studied in July 2026 was not built).

## 4. The loader: where the database's integrity rules become code

One transaction per unit version:

- **Idempotent by natural key.** `instruments` on `(source_id, national_id)` → `legal_units` → `legal_unit_versions` on `source_version_id` (falling back to `(legal_unit_id, valid_from)`) → `unit_texts` on `(version_id, lang, authenticity)` → `chunks`. Re-running an ingest is a no-op, which makes re-run the resume mechanism.
- **Units reconcile by article identity, not path.** A full-code ingest nests an article under its book and chapter (`liv_1.art_197`); the same article fetched alone arrives with a flat path (`art_197`). Non-container units therefore match an existing row by `national_id` or `citation` first, with `(instrument_id, path)` as the fallback.
- **Supersession in one transaction.** Before inserting a version, `_chain_versions` closes the open or overlapping version that precedes it, and bounds an open-ended incoming version at a later version already held. The GiST exclusion constraint stays as the backstop.
- **Snapshot key enforced by construction.** A `VersionIR` cannot reach the loader without the `fetch_snapshot_id` returned by `SnapshotClient`.
- **Chunking at load time, embedding never.** Chunks are written synchronously, so keyword search is live at once. Vectors and translations are derived later by `embed` and `translate` jobs on the worker; the ingester depends on no model.

Database access is psycopg 3 and plain SQL, no ORM.

## 5. Freshness canaries

A convenient mirror can lie about what is in force. Each adapter therefore states known facts:

```python
CanaryFact(citation="CGI art. 197", assert_latest_start_gte=date(2025, 2, 16),
           reason="LF2025 rewrote the income-tax brackets; older resolvers are stale.")
```

`core/canary.py::check_canaries` looks each fact up in the legislation database: an article whose newest version starts earlier means the corpus is stale for that year. `cli canary [CC …]` prints one line per fact and exits 1 when one is stale or missing. Matching is on the folded citation, never on trigram similarity.

Not built: gating a resolver on its canary with a fallback to another resolver, and running the canaries on a schedule.

## 6. Jobs, not hand-run commands

The ingester is a library and a CLI. In normal use every run is an `ops.jobs` row executed by the worker (ADR 0004): `ingest` (an act, a document, a Country Report), `embed`, `translate`. The CLI prints `@progress {json}` lines and a final `@result {json}` line, which the worker turns into job events and the job's result. A developer can run the same commands by hand (see [ingest/README.md](ingest/README.md)).

## 7. What a new country costs

| Layer | Country N |
|---|---|
| Schema, loader, chunker, snapshots, canary runner, CLI | no change |
| Seed rows (`jurisdictions`, `sources`, `lang_fts_config`) | a numbered migration and `seed.sql` |
| `resolve` | a thin client for the national index, or a curated alias table |
| `fetch` | the national portal or API client: the new work |
| `parse` | national format → IR; pure and fixture-tested |
| Canary fact | one fact known to have changed per tax year |
| Scout | an entry in `nomoscope_workflow/scout_sources.py` (a test compares it with `url_source`) |

Lines to hold: no country-specific columns in the IR (use `metadata`); no country conditionals in `core/`; no adapter writing SQL.

## 8. Tech choices

`httpx`, `tenacity` (retry and backoff, for fetchers; `SnapshotClient` does not retry), `pydantic` v2, `psycopg` 3, `pypdf` (contributed PDFs), `typer`, `pytest`. Python ≥ 3.12. No crawl framework and no scheduler; the queue is the worker's `ops.jobs` table.
