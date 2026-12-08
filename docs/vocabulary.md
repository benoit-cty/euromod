# Vocabulary — Nómos / EUROMOD assisted parameter update

The glossary annex. The project's own terms (instrument, trust class, system year, job, golden
case…) are defined in [CONTEXT.md](../CONTEXT.md); this page holds what CONTEXT.md does not:
the words of **EU legal informatics** (ELI, consolidation, hierarchy of norms), of the
**national legal data sources** (Légifrance, DILA, Tricoteuses, TAR, eISB, BOE, BWB), of
**EUROMOD** (system year, `def_const`, spine) and of **retrieval** (chunk, hybrid search, RRF).

Not here, on purpose: the workflow steps, the scout, the routings and the verdicts are described
in [Nomoscope-agentic-workflow/README.md](../Nomoscope-agentic-workflow/README.md), and
OpenFisca's role in [Param_Schema/openfisca_france_usage.md](../Param_Schema/openfisca_france_usage.md).

## Contents

1. [Levels of law](#1-levels-of-law)
2. [Identifiers: ELI, national ids, `rag://`, `euromod://`](#2-identifiers-eli-national-ids-rag-euromod)
3. [Legal data sources per country](#3-legal-data-sources-per-country)
4. [EUROMOD vocabulary](#4-euromod-vocabulary)
5. [RAG and retrieval vocabulary](#5-rag-and-retrieval-vocabulary)

---

## 1. Levels of law

"Level" is used in several senses in this repo. They are worth keeping apart.

### 1.1 Hierarchy of norms (which text is legally superior)

The classical pyramid, in the words each country uses:

| Level | France | Lithuania | Ireland |
|---|---|---|---|
| Statute (parliament) | *loi* — incl. the annual *loi de finances* (LF) and *loi de financement de la sécurité sociale* (LFSS) | *įstatymas* | Act (e.g. Finance Act) |
| Government regulation | *décret* | *Vyriausybės nutarimas* | Statutory Instrument made by the Government (an Order) |
| Ministerial order | *arrêté* | *ministro įsakymas* | Statutory Instrument made by a Minister (most Regulations) |
| Administrative guidance | *circulaire*, BOFiP | official commentary | Revenue guidance |

In Ireland «Statutory Instrument» is a form, not a level: who made it decides the level ([ADR 0007](adr/0007-one-model-of-legal-instruments-across-countries.md)).

This matters practically, not theoretically: **many EUROMOD values are not in the statute**.
The statute defines the concept and delegates the number to an annual *arrêté* / *nutarimas* /
SI. That is why the scout's per-country configuration lists exactly these act kinds.

### 1.2 Codified vs. amending text (the consolidation level)

A *loi de finances* is mostly an **amending** text: its articles rewrite articles of the CGI,
CSS, etc. What a parameter should cite — and what point-in-time retrieval serves — is the
**consolidated code article as in force on a date** (CGI art. 197, version of 2025-01-01),
not the LF article that produced it. Hence two ingestion targets, mapping onto the two French
*fonds* (see §3): **JORF** = the act as published (authentic, frozen); **LEGI** = the
consolidated dated versions.

### 1.3 Structural levels in the database

The five nested levels of [Nomotheca-RAG/db/schema.sql](../Nomotheca-RAG/db/schema.sql):

```
instrument            a law / code / act as a citable whole      ("Code général des impôts")
 └─ legal_unit        a timeless structural slot                 ("CGI, art. 197")
     └─ legal_unit_version   one consolidated state + validity daterange   ← the temporal truth
         └─ unit_text        one language rendering (authentic / official / machine translation)
             └─ chunk        the retrieval grain AND the citable target
```

Key rules encoded there:

- **point-in-time = `WHERE validity @> :as_of`**. Relations between instruments
  (`instrument_relations`: amends, repeals, implements) serve provenance and discovery, and
  retrieval follows `implements` from a parent provision down to the delegated instrument
  ([ADR 0007](adr/0007-one-model-of-legal-instruments-across-countries.md)). They do not
  replace validity: a repeal is applied by closing the version's validity.
- a renumbered article is a **new** `legal_units` row, never a mutated one;
- an exclusion constraint forbids two overlapping versions of the same unit — closing the old
  version and inserting the new one happen in the same transaction;
- `chunks.id` is the **`jrc_database_id`** a parameter citation carries, with character offsets
  into `unit_texts.content`, which is what makes the verbatim check mechanical.

### 1.4 Source-trust levels

Which text may be used as evidence is a fourth sense of "level": the source-trust class
(`evidence`, `guidance`, `context`). It is defined in [CONTEXT.md](../CONTEXT.md) ("Trust") and
decided in [ADR 0001](adr/0001-guidance-is-citable-evidence-with-a-visible-class.md) and
[ADR 0006](adr/0006-collective-agreements-are-evidence.md).

---

## 2. Identifiers: ELI, national ids, `rag://`, `euromod://`

**ELI — European Legislation Identifier.** An EU-wide convention (Council conclusions
2012/C 325/02) for giving every legal act a stable, structured HTTP URI, so that acts can be
cited and linked across member states. Example:

```
https://www.legifrance.gouv.fr/eli/loi/2025/2/14/ECOX2423405L/jo/texte
```

Three things to know when reading this repo:

- **Deployment is uneven.** `sources.supports_eli` is a per-source boolean; Ireland's eISB mints
  clean ELIs (`.../eli/1997/act/39/section/15`), France exposes an `ELI_ALIAS` in the DILA
  metadata, Belgium's Justel has only partial ELI.
- **Three ELI columns exist**, at three levels: `instruments.eli` (the act),
  `legal_units.eli` (the article), `legal_unit_versions.eli_version` (that article *at a date*,
  when the source mints a versioned ELI).
- ELI is a *citation* identity, not the internal key. Internally everything is a UUID.

**National ids** — the identifier the national system actually keys on, stored in
`instruments.national_id` / `legal_units.national_id` / `legal_unit_versions.source_version_id`:
`JORFTEXT000051168007` (a French act as published), `LEGIARTI000051212954` (one consolidated
version of one article), `LEGITEXT…` (a whole code), `NOR` (the French inter-ministerial
reference), `KALITEXT…` / `KALIARTI…` (a French collective agreement and its articles),
`TAR.xxxxxxxxxxxx` or a 32-hex id (Lithuania), `1997/act/39` (Ireland), `BOE-A-…` and the
regional gazettes' ids such as `BOCM-m-…` (Spain), `BWBR…` and `stcrt-<year>-<n>`
(Netherlands), `numac` (Belgium).

**`jrc_database_id`** — how a citation points into the corpus today: it is `chunks.id`, with
character offsets into `unit_texts.content`. Parameters, proposals and citations are rows of
the `params` schema in the same database.

**`rag://` URIs** — an earlier design for the same link, still resolvable by the SQL function
`resolve_rag_uri()` but written by no code:

```
rag://chunk/{uuid}              exact chunk
rag://version/{uuid}            a specific consolidated version
rag://unit/{uuid}               unit, version in force today
rag://unit/{uuid}@2025-06-01    unit, version in force at that date
```

**`euromod://` URIs** — the identity of a parameter on the model side:

```
euromod://FR/tinkt_fr/def_const/$tin_upthres1
        country / policy / function / parameter
```

---

## 3. Legal data sources per country

### France

| Term | What it is |
|---|---|
| **Légifrance** | The official French legal portal (legifrance.gouv.fr) — the canonical *human* URL for a citation. Protected by DataDome anti-bot; scraping it is inappropriate and fragile, so it is used as the citation URL and for manual spot-checks, not as a fetch source. The one exception is *resolution*: an ELI-form URL is followed to its `/jorf/id/JORFTEXT…` redirect (headless browser as fallback) to obtain the DILA id, and nothing else is read. See [ADR 0002](adr/0002-legifrance-eli-urls-resolve-through-a-browser-fallback.md). |
| **DILA** | *Direction de l'information légale et administrative* — the public body that publishes Légifrance and, crucially, the **open-data dumps** (`echanges.dila.gouv.fr`): full + daily incremental `tar.gz` of the LEGI and JORF XML. Authoritative, no auth, but consuming it means rebuilding a stock+delta pipeline. |
| **JORF** | *Journal officiel de la République française* — the *fonds* of acts **as published** (authentic, frozen). Ids `JORFTEXT…`. |
| **LEGI** | The *fonds* of **consolidated, dated** versions of codes and articles. Ids `LEGITEXT…` (code), `LEGIARTI…` (article version). This is where point-in-time retrieval lands. |
| **Tricoteuses** | A community project ([tricoteuses.fr](https://tricoteuses.fr/), named after the *tricoteuses* of the French Revolution) that converts the DILA dumps into **per-document JSON files in git**, updated daily, fusing LEGI + JORF. This is what the FR adapter actually fetches from: `git.tricoteuses.fr/dila/donnees_juridiques`, path scheme `{FOND}/{TYPE}/` + the id's digits 9–16 in pairs. Advantages: no anti-bot, id-addressable, and a git commit SHA makes a perfect reproducibility marker. See [France_sources_analysis.md](../Nomotheca-RAG/France_sources_analysis.md). |
| **KALI** | DILA's *fonds* of collective agreements, published as dumps only. The adapter keeps a local copy and reads `KALITEXT…` / `KALIARTI…` documents from it as source `FR-KALI`. Collective agreements are evidence ([ADR 0006](adr/0006-collective-agreements-are-evidence.md)). |
| **Moulineuse** | The Tricoteuses PostgreSQL database (schemas `legifrance`, `assemblee`, `senat`, …) and its MCP server. It was planned as a resolver ("which `LEGIARTI` is CGI art. 197 on this date?") and was **not built into the adapter**. |
| **Canutes** | A sister community API built on the same DILA data (named after the Lyon silk workers), not used here; prior experience there includes Anubis anti-bot blocking. |
| **PISTE** | The French state API platform (AIFE) hosting the **official Légifrance API** (OAuth2, point-in-time capable: `/consult/getArticle`, `/consult/legiPart`…). A candidate fetch and search source for an institutional JRC deployment; no account yet ([roadmap.md](roadmap.md) §6). |

The FR adapter splits **resolve** from **fetch** (id → raw JSON, from Tricoteuses) so each half can
be replaced independently. The resolver accepts DILA ids, Légifrance ELI URLs and NOR references;
it refuses a free-text citation.

### Other countries

Five pilot countries have EUROMOD parameters (FR, ES, IE, LT, NL). Estonia, Finland and Italy have
a corpus adapter only. Each country's `*_sources_analysis.md` under
[Nomotheca-RAG/](../Nomotheca-RAG/) has the detail.

| Country | Source | Notes |
|---|---|---|
| **Ireland** | **eISB** (Irish Statute Book), the **Law Reform Commission**'s revised Acts, the eISB **Legislation Directory**, the **Oireachtas** Open Data API | eISB serves whole-act XML and statutory instruments at ELI-pattern URLs but has no query API. The revised Acts give consolidated text. The directory gives the relations between instruments. The Oireachtas API is a *resolver only* (act year/title → act number). |
| **Lithuania** | **TAR** (*Teisės aktų registras*), portals `e-seimas.lrs.lt` / `e-tar.lt`, Spinta open-data API | The official API is enough; no community mirror. `/asr` is the index of dated **consolidations** (the value history); a bare id fetches only the act as published. |
| **Spain** | **BOE** | Ids `BOE-A-…`. The consolidated API also serves the autonomous communities' consolidated texts under their own gazette ids; an act with no consolidated text is read from the daily gazette. Regional acts are child jurisdictions ([ADR 0003](adr/0003-regional-acts-are-child-jurisdictions-scoped-by-the-parameter-region.md)). |
| **Netherlands** | **wetten.overheid.nl** / BWB, Juriconnect refs; the **Staatscourant** | Ids `BWBR…` for consolidated regulations, `stcrt-…` for amounts published in the gazette. |
| **Estonia** | **Riigi Teataja** (`riigiteataja.ee`) | Corpus adapter since 27 Nov 2026. |
| **Finland** | **Finlex** open data (`opendata.finlex.fi`) | Corpus adapter since 27 Nov 2026. |
| **Italy** | **Normattiva** open-data API | Corpus adapter since 27 Nov 2026. |
| **Belgium** | **Justel / Moniteur belge** | Seed row only, no adapter. `numac` identifiers, partial ELI, and two *authentic* language versions (fr + nl [+ de]), which is why `unit_texts` allows several rows with `authenticity='authentic'`. |

---

## 4. EUROMOD vocabulary

| Term | Meaning |
|---|---|
| **EUROMOD** | The EU-wide tax-benefit microsimulation model maintained by JRC.B.2 — the consumer of everything here. |
| **System / system year** | EUROMOD ships one system per country per year (`FR_2025`). One workflow run verifies exactly **one** system year (`--year 2025`). |
| **Policy** | A block of the model's spine (`tin_fr` = income tax, `tscse_fr` = employee social contributions, `bch00_fr` = child benefit). |
| **`def_const`** | The "define constants" function of a policy — where the numeric constants live. ~700 exported `def_const` constants form the parameter corpus of the pilot. |
| **`model_target`** | The `euromod://COUNTRY/policy/function/$param` URI identifying one parameter (§2). |
| **`spine_order`** | The position of the parameter's policy in EUROMOD's ordered execution spine — ordering information carried through from the export. |
| **Country Report (CR)** | The annual, per-country prose documentation of what the model implements. **Context, never evidence** (§1.4), but the best acronym → national-name dictionary available; it drives the frame step's enrichment. |
| **`as_of` / reference date** | The date used to select in-force law. The workflow takes a system year (`--year`) and derives the dates from it; only `nomokrisis-eval run` still takes `--as-of`. |
| **`temporal_basis`** | `in_force` (default), `income_year` or `start_of_year`. Curated, never derived from the export. |
| **`start_of_year`** | A parameter EUROMOD holds at its 1 January value (`schema.start_of_year_as_of`): a change during year Y first appears in system year Y+1. |
| **`income_year`** | The FR income-tax family. EUROMOD system year Y holds the schedule enacted by the finance act for Y and applies it to the incomes of Y; French law and OpenFisca label that schedule "income Y−1" («impôt 2025 sur les revenus 2024»). The income year is therefore the law's label, one year before the system year (`schema.income_year_for`), used to find the text. So retrieval targets 1 July of the year after the income year (the system year), proposals **back-date** `valid_from` to 1 January of the income year, and the critique's budget-act-window check catches a version too old to be that year's value. The flag is **curated** (in the parameter JSON), never derived from the export. |
| **`provisional`** | Routing for an `income_year` parameter whose enacting act is not in the corpus yet: there *is* a best-available value, but it cannot be confirmed for year Y. Accept is blocked in the UI. Distinct from `not_found` — this is a normal state of the world, not a failure. A consolidated code article in force on the retrieval date is not provisional, however old its version (`temporal._consolidated_in_force`). |
| **`national_team_source`** | Parameters that are not legislation-derivable (national-team estimates, imputations). They route around the pipeline and are **never overwritten**. |
| **`derived`** | Parameters whose value is a formula over others (`$PSS * 4`, ~75 % of FR params are formula strings). Legislation never states them directly, so the **anchor** parameter is what gets updated. |
| **Readiness** | A pre-run corpus check ([readiness.py](../Nomoscope-agentic-workflow/pipeline/src/nomoscope_workflow/readiness.py)): are the two finance-act vintages for year Y ingested *and embedded*? Printed once as a banner instead of surfacing as N critique failures. |
| **Weighted average / period suffixes** | EUROMOD sometimes encodes a mid-year change as a weighted annual average, and carries period suffixes (`#m`, `#y`, …). Value comparison must **normalise**, never string-match. Nómos proposes the amount in force with its start date, never an average. |
| **99999999999** | An instrumental EUROMOD value meaning *infinity*; must be excluded from value comparisons. |
| **A system year is the whole year** | EUROMOD reads a policy year at 30 June, so retrieval dates are mid-year (`2025-07-01`). Since decision D-019 (30 Nov 2026) Nómos also proposes a change that enters into force later in the year, with its start date ([07_risks-and-decisions.md](07_risks-and-decisions.md)). |

---

## 5. RAG and retrieval vocabulary

| Term | Meaning |
|---|---|
| **RAG** | Retrieval-Augmented Generation. Here it is a **lazy, agent-populated** RAG: the corpus is not crawled upfront, it grows as parameters need it (see [RAG_architecture_and_implementation.md](../Nomotheca-RAG/RAG_architecture_and_implementation.md) §2.1). |
| **Archive-first** | Nothing is parsed before the raw payload is snapshotted with its sha256 into `fetch_snapshots`. No text exists in the DB without an origin row — `legal_unit_versions.fetch_snapshot_id` is `NOT NULL`. |
| **Chunk** | The retrieval grain and the citable target. `seq = 0` is the whole unit; large units split into `seq 1..n` with character offsets into `unit_texts.content`. |
| **`context_header`** | The breadcrumb prefixed to a chunk for search and display: *"Code général des impôts > Art. 197 (vig. 2024-01-01)"*. It is indexed with higher weight (`setweight(…, 'A')`) than the body. |
| **FTS** | Postgres full-text search over `tsvector`, with a **per-language configuration** (`fts_fr`, `fts_lt`, …) combining a stemmer with `unaccent`. Lithuanian, Irish and Estonian have no built-in stemmer and fall back to `simple`. |
| **BGE-M3** | The multilingual embedding model used for the vector leg (1024 dimensions), run by the worker (torch on a GPU, **OpenVINO** on an Intel CPU). The model is a registry id: a query must be encoded by the model that embedded the corpus. Its `fix_mistral_regex` flag is a known breakage — leave it off. |
| **`halfvec`** | pgvector's fp16 vector type: half the storage, negligible recall loss. Indexed with **HNSW**. |
| **Hybrid search / RRF** | The two legs, full text search and embeddings vector proximity, are merged with **Reciprocal Rank Fusion**: `1/(60+rank_fts) + 1/(60+rank_vector)`, plus a guaranteed bonus for the vector top-3 (because `ts_rank_cd` has no IDF, common fiscal terms let long amending acts crowd the FTS leg). The workflow's search halves the full-text weight (`retrieval.FTS_WEIGHT = 0.5`); the applications keep full weight. |
| **Citation fast path** | Before any search: a trigram match of the previously-recorded citation against `legal_units.citation`. If a parameter already cites CGI art. 197, go straight there. |
| **`method`** on a hit | How a chunk reached the trace: `citation`, `fts`, `vector`, `hybrid` and `country_report` come from search. The others are followed, not searched: **`sibling`** (another chunk of an already-retrieved article, needed when a value and its applicability clause sit in different chunks), `later_in_year` (a version that starts later in the system year), `later_amendment` and `amending` (texts amending the article), `delegated` (an instrument made under the provision), `located` (a source the model named, looked up in the corpus). `manual` and `external` mark a citation a person or an assistant supplied. |
| **`score`** on a hit | The **RRF fusion score** — an unbounded, run-relative pseudo-rank. It is not a probability and not comparable across runs. Do not read it as confidence. |
| **`recall@k` / `retrieval_hit`** | Eval KPI: did the ground-truth citation appear anywhere in the retrieval trace? Distinguishes "retrieval missed it" from "the model misread it". |
| **PydanticAI** | The library used for the two LLM calls; the model is forced to return a validated Pydantic object (`ProposalDraft`, `CritiqueFindings`) rather than free text. |
| **Provider-prefixed model string** | Every model is named `provider/model` — `anthropic/…`, `openai/…`, `azure_openai/…`, `openrouter/…`, `together/…`, `jrc/…` (JRC's gateway), any OpenAI-compatible endpoint declared in `.env`, plus `mock/…` for key-less demos and deterministic tests. See [llm-providers.md](llm-providers.md). Nothing in the pipeline knows the provider: multi-provider support is a contractual requirement (Activity 5 compares LLMs). |
| **Phoenix** | Arize Phoenix, the OTLP trace viewer at `localhost:6006`. Every run is one trace; `ReviewItem.phoenix_trace_id` links a queue item to it. Mock runs trace identically to real ones. |
| **EcoLogits** | The methodology used to estimate the environmental impact of LLM calls, computed offline from Phoenix token counts ([impact.py](../Nomoscope-agentic-workflow/pipeline/src/nomoscope_workflow/impact.py)). |
