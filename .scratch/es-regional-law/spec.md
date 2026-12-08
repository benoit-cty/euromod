# ES regional law: agents find it on the web and ingest it

Status: ready-for-agent (issues 01–02 first; region issues 03–10 after them; 11 is for a human)
Created: 2026-11-26
Follows: the closed effort on jurisdictions and region-scoped retrieval (ADR 0003; its BOE coverage measurement is `boe-regional-coverage.md` here) and `.scratch/corpus-gaps-20261126/` (the not-found list this effort works from)
Glossary: CONTEXT.md. Decisions: docs/adr/0001 (source-trust class), 0003 (regional acts are child jurisdictions), 0004 (the worker executes everything).

## Goal

Spanish regional parameters (the `rgNN` / `regNN` constants of `tin_cons_es`, `bchrg_es`, `poanc_es`, `bsarg_es`) route `not_found` because the regional text that states their 2025 value is not in the corpus. Agents search the official regional sources on the web, add the text through the existing ingestion pipeline, and prove each addition with one test: **the value EUROMOD holds for 2025 now appears in a provision of that region in force on 1 July 2025.**

Agents do not run the pipeline (LLM budget). A human re-runs the parameters at the end (issue 11).

## The work, measured (26 November 2026)

271 regional parameters are not found (`.scratch/corpus-gaps-20261126/not_found_parameters.csv`, `country = ES`, `region` not `National`). The value checker (`tools/value_check.py`, baseline in `baseline_20261126.csv`) sorts them:

| Checker status | Parameters | What it means | Agent action |
|---|---|---|---|
| no checkable value | 144 | EUROMOD holds 0 or its `99999999999` placeholder: an unused tax bracket, or a benefit the region does not have. No text states it. | **Skip.** Out of scope (see below). |
| not in corpus | 23 | The value appears in no provision of the region or the State. | **Find and ingest.** The clearest targets. |
| only in State law | 27 | The value appears only in a State act. | **Check first** whether the region has its own text; see the foral warning below. |
| in region, round number only | 54 | A round number (400, 18 %) was found, possibly by coincidence. | **Open the provision.** If it is not the right rule, find and ingest. |
| in region | 23 | A distinctive number was found in a provision of the region in force on the date. | **Skip** for ingestion; issue 11 checks why the pipeline missed it. |

So the agents' real work list is **90 parameters**: the 104 in the middle three rows, less 14 Basque and Navarra income-tax parameters set aside by the warning below. Each region issue lists its own.

### Warning: País Vasco and Navarra income tax

EUROMOD's `tin_rg21_*` (País Vasco) and `tin_rg22_*` (Navarra) values are the **State's general scale** (Ley 35/2006, art. 63: 9.5 % to 12,450 €, 12 % to 20,200 €, 15 % to 35,200 €, 18.5 % to 60,000 €, 22.5 % above), not the foral scales those territories actually apply. Ingesting the three Basque *normas forales* or Navarra's foral IRPF text (already ingested on 26 November) will not produce these values. This is a modelling question for the EUROMOD Spain team, recorded in issue 11. Agents working on issues 03 and 05 do **not** ingest foral IRPF texts for these parameters.

## How an agent works

### Setup

Agents run as Claude Code sessions **on the machine that runs the worker**, at the repo root, with:

- the repo `.env` (database access as the owner login);
- `podman exec` access to the worker container. The commands below write `nomergon-worker-direct`, the container on a JRC VDI; on the dev box it is `nomergon-worker-cdi` (`podman ps` shows which one runs);
- web search and page fetch.

A colleague's machine with only the search-only login (`nomos_search`) cannot ingest. Run **at most three agents at once**: the worker has three job slots and one GPU.

Start an agent with, for example:

> Read `.scratch/es-regional-law/spec.md`, then work `.scratch/es-regional-law/issues/04-cantabria.md`. Follow the spec's rules.

### The loop, for each parameter in the issue's work list

1. **Read the parameter.** Its row in `.scratch/corpus-gaps-20261126/not_found_parameters.csv` gives the description, the value EUROMOD holds for 2025 (`value_euromod_holds`), and the sources the pipeline asked for (`sources_asked_for`). Those requests are a lead, not a fact: they have named the wrong act before.
2. **Check the corpus first.** Run `tools/value_check.py <region>`. Then look for the act by title or number:
   ```sql
   SELECT j.code, i.national_id, i.title_search FROM instruments i JOIN jurisdictions j ON j.id = i.jurisdiction_id
   WHERE j.code LIKE 'ES%' AND i.title_search ILIKE '%Decreto 23/2007%';
   ```
   If the act is held but the value is not, the held version is probably not the 2025 one: look for the amending act or the annual budget law.
3. **Find the text on the web, in this order of preference:**
   1. **BOE consolidated legislation.** Regional *leyes* and *decretos legislativos* are often there. Search BOE's index (this works as of 26 November 2026, although the September spec says it does not):
      ```
      GET https://www.boe.es/datosabiertos/api/legislacion-consolidada?query={"query":{"query_string":{"query":"titulo:\"Ley 2/2024\""}}}&limit=30
      Accept: application/json
      ```
      Pick the result whose `departamento` is the right community. Its `identificador` (`BOE-A-…`, or a regional id such as `BOA-d-2005-90006`) is what you ingest.
   2. **BOE daily gazette (published, not consolidated).** Regional laws are republished in BOE's -A- series. The ingester falls back to the gazette XML when BOE has not consolidated an act. Use the same `instrument` route with the `BOE-A-…` id from `boe.es/diario_boe/txt.php?id=…`.
   3. **The region's own official gazette or legal portal** (listed in each issue), as a contributed document. Decrees, orders, resolutions and *normas forales* are usually only here. Prefer the HTML page over the PDF, and the Spanish-language version (`lang: es`).
4. **Check the document before ingesting.** Open it and confirm three things:
   - its title and subject are what the parameter needs (on 26 November a Balearic "Ley 1/2014" was ingested on a wrong lead: it is about assistance dogs);
   - it states the value, or the rule the value comes from;
   - it is in force on 1 July 2025.
5. **Ingest through the worker.** Never run the ingest CLI directly against the database.
   - BOE id:
     ```bash
     podman exec nomergon-worker-direct /app/.venv/bin/nomergon submit ingest --wait \
       --payload '{"command":"instrument","jurisdiction":"es","national_id":"BOE-A-2025-940"}'
     ```
     The act is filed under its region automatically, from BOE's `departamento`.
   - Contributed document:
     ```bash
     podman exec nomergon-worker-direct /app/.venv/bin/nomergon submit ingest --wait --payload '{
       "command":"document", "source":"https://boc.cantabria.es/…",
       "jurisdiction":"ES-CB", "lang":"es",
       "title":"Decreto 23/2007, de 1 de marzo, …",
       "kind":"decreto", "valid_from":"2025-01-01"}'
     ```
     Rules for these fields:
     - `jurisdiction` is the **region code**, never `ES`: a regional text filed under `ES` would be offered as evidence for every region (ADR 0003).
     - `valid_from` is the date the text is in force from, not today's date.
     - `kind` takes the Spanish kinds that issue 01 adds (`ley`, `decreto`, `decreto_legislativo`, `decreto_foral`, `norma_foral`, `orden`, `resolucion`). They map to evidence. Never use `other` for a legal text: it maps to guidance.
6. **Embed once per batch,** after your last ingest:
   ```bash
   podman exec nomergon-worker-direct /app/.venv/bin/nomergon submit embed --wait
   ```
   It embeds only what has no vector yet, so it is safe to run after another agent's batch.
7. **Prove it.** Re-run `tools/value_check.py <region>`. The parameter should now read `in region`. For a round number, open the provision and check by hand.
8. **Log it** in the issue's `## Log` table (format in each issue), one row per document ingested or per parameter given up on.

### Choosing the version: 2025, not "the latest"

Portals publish consolidated texts "updated to" a date. A text updated to 1 January 2026 states 2026 law, and its `valid_from` would be 2026-01-01, so it cannot serve system year 2025.

In order of preference:

1. the consolidated edition in force on 1 July 2025, if the portal keeps old editions;
2. the act that set the 2025 value (usually the 2025 budget law or an amending decree), with its own `valid_from`;
3. the original text, if nothing has amended the relevant article since.

Contributed editions of the same document are chained by `contributed/series.py`. Read how it keys a series before you ingest two editions of one text.

### Rules

- **Official sources only:** `boe.es`, and the gazettes and portals listed in the issues (the regional government's own domain). Never ingest a third-party copy (iberley, noticias.juridicas, vlex, Wolters Kluwer, a law firm or newspaper page) or the EUROMOD Country Report, which is context only. These may be used to *find* an act, not as its source.
- **No LLM jobs.** Submit no `workflow`, `eval`, `translate`, `chat` or `draft-golden` jobs. Issue 11 is the human's.
- **Delete nothing.** If you ingest something wrong, log it as `MISTAKE` and move on. A human removes it.
- **Edit no code** outside issue 01. If ingestion parses badly (one unit for a whole decree, tables broken apart), stop, note it in the issue's Comments, and set `Status: needs-info`.
- **Timebox:** about 15 minutes or 5 searches per parameter. Then log it `NOT FOUND ONLINE` with what you tried, and move on.
- **Stop and ask** (`Status: needs-info`, with a comment) when:
  - a portal needs a login or a captcha;
  - the only copy you find is unofficial;
  - two official sources disagree on the value;
  - the only file is a scanned image;
  - the 2025 value you find differs from EUROMOD's. That last one is a finding, not a failure: log it.
- **Claim before working:** set `Status: claimed`, save, then start (docs/agents/issue-tracker.md). One agent per issue.

## Issues

| # | Issue | Who | Blocked by |
|---|---|---|---|
| 01 | Spanish document kinds for regional jurisdictions | agent (code) | — |
| 02 | Pilot: one regional gazette document, end to end | agent | 01 |
| 03 | País Vasco | agent | 01, 02 |
| 04 | Cantabria | agent | 01, 02 |
| 05 | Navarra | agent | 01, 02 |
| 06 | Canarias and Illes Balears | agent | 01, 02 |
| 07 | Cataluña and Comunitat Valenciana | agent | 01, 02 |
| 08 | Castilla-La Mancha and Castilla y León | agent | 01, 02 |
| 09 | Madrid, Región de Murcia and Aragón | agent | 01, 02 |
| 10 | Andalucía, Galicia, Extremadura, La Rioja, Asturias, Ceuta, Melilla | agent | 01, 02 |
| 11 | Re-run the parameters and measure; open questions | human | 03–10 |
| 12 | Budget acts from the daily gazette: what remains, and the regional golden cases | human, then agent | — |

Issues 03–10 are independent: run any three at a time.

## Out of scope

- **The 144 zero and placeholder parameters.** They need a pipeline change (route "the region has no such bracket or benefit" from EUROMOD's own data, or mark them so the scout does not search), not ingestion. Issue 11 records this.
- **State (national) parameters:** 33 not found, mostly with their acts held. That is a retrieval question.
- **Versions before 2025.** Only system year 2025 is targeted.

## Housekeeping found while writing this

- **Delete the Balearic Ley 1/2014** (`BOE-A-2014-3754`, assistance dogs), ingested by mistake on 26 November 2026.
- **The BOE daily-gazette fallback is built** (`countries/es/diario.py`, the 404 fallback in `countries/es/fetcher.py`). What it left open is issue 12.
