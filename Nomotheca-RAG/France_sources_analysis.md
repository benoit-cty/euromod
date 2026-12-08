# France — legislation sources

*Companion to [`11_database-model.md`](11_database-model.md). Sections 1 and 2 are the source study of 8 July 2026, kept because they explain why the adapter reads what it reads. Section 3 says what the adapter does today; where the two differ, section 3 is right.*

---

## 1. Framing: what we actually need to ingest

The two anchor texts:

| | Loi | JORF id | Published |
|---|---|---|---|
| LF2025 | LOI n° 2025-127 du 14 février 2025 de finances pour 2025 | `JORFTEXT000051168007` | JO 2025-02-15 |
| LF2026 | LOI n° 2026-103 du 19 février 2026 de finances pour 2026 | `JORFTEXT000053508155` | JO 2026-02-20 |

(Plus, for context, the *loi spéciale* n° 2025-1316 du 26 décembre 2025 that bridged the gap before LF2026.)

**A loi de finances is mostly an *amending* text.** Its articles rewrite articles of the CGI, CSS, etc. What EUROMOD parameters cite — and what point-in-time retrieval must serve — is the **consolidated code article** (e.g. CGI art. 197 *version in force on 2025-06-01*), not the LF article that produced it. So the crawler has two targets, mapping onto two DILA fonds:

1. **JORF** — the LF as published (authentic, frozen). Ingested as an `instrument` whose units answer *"what did the budget law change this year?"*.
2. **LEGI** — the consolidated, dated versions of the code articles the LF touches. These become `legal_unit_versions` with `daterange` validity; this is where the citation fast path and point-in-time queries land.

Concrete proof of why versions matter — CGI art. 197 §1 first-bracket threshold across the three consolidations:

| Version id | In force from | Threshold | Produced by |
|---|---|---|---|
| `LEGIARTI000048805432` | 2024-01-01 | 11 294 € | LF2024 |
| `LEGIARTI000051212954` | 2025-02-16 | 11 497 € | LF2025 |
| `LEGIARTI000053542636` | 2026-02-21 | 11 600 € | LF2026 art. 4 |

## 2. Candidate sources, evaluated

### A. Tricoteuses git mirror — `git.tricoteuses.fr/dila/donnees_juridiques` (JSON)

Community project ([tricoteuses.fr](https://tricoteuses.fr/)) that converts the official DILA dumps to per-document JSON files in git. Fusion of **LEGI + JORF**, ~6.3 GB packed, updated from DILA incremental tarballs **daily** (commit messages name the exact `LEGI_YYYYMMDD-*.tar.gz` applied).

- Path scheme: `{FOND}/{TYPE}/` + the id's digits 9–16 in pairs, e.g. `JORFTEXT000051168007` → `JORF/TEXT/00/00/51/16/80/JORFTEXT000051168007.json`. Raw fetch: `https://git.tricoteuses.fr/dila/donnees_juridiques/raw/branch/main/<path>`.
- A `JORFTEXT`/`LEGITEXT` file is **metadata + structure skeleton only** (~6 KB): ELI, NOR, dates, and `STRUCT.LIEN_SECTION_TA` / `LIEN_ART` links. Sections are separate `SCTA` files, article versions separate `ARTI` files. "One chunk per article" therefore means walking `TEXT → SCTA* → ARTI`.
- `ARTI` files carry exactly what the DB model needs: `DATE_DEBUT`/`DATE_FIN` (→ `legal_unit_versions.validity`), `ETAT`, ELI, `CONTEXTE` (ancestry), `BLOC_TEXTUEL.CONTENU` (HTML), `LIENS` (amends/cites edges → `instrument_relations`), and the full sibling-version list.

**Two traps found by probing:**

1. **Anti-bot protection (Anubis).** Browser-like user agents get a challenge page; plain `curl`, the git protocol and the Gitea API pass *today*. The fetcher treats access as fragile: low volume, every response archived.
2. **Stale navigation metadata.** The new version files are present (both LF2025 and LF2026 versions of art. 197 exist as files), **but** the CGI structure files and superseded article files are not consistently rewritten: the section file still lists the 2024-01-01 version as `VIGUEUR`/`fin 2999-01-01`, and the CGI `TEXT` file claims `DERNIERE_MODIFICATION: 2024-11-21`. A naive tree walk therefore returns the **wrong "in force" version** (it served us the 11 294 € barème as current). Direct fetches by known `LEGIARTI` id are fine; *discovering* the right id from the mirror's tree is not reliable.

### B. Other sources looked at

| Source | Finding | Used? |
|---|---|---|
| Cloning the Tricoteuses repos | Works, and a commit SHA would be a good freeze label, but it is 6 GB (JSON) to 29 GB (Markdown) for a few hundred articles | No |
| Tricoteuses MCP server "Moulineuse" (`mcp.code4code.eu`) | A PostgreSQL copy of the DILA data without the stale-metadata problem: one SQL query resolves (code, article number, date) to a `LEGIARTI` id. Community-run, no SLA | No (see §3) |
| Tricoteuses Markdown repo (`textes_juridiques`) | Clean text with the ancestry breadcrumb, but months behind the JSON repo | No |
| legifrance.gouv.fr HTML | The canonical human URLs, behind DataDome. Recorded as the citation URL; never scraped for text | Redirects only (§3) |
| DILA open data (`echanges.dila.gouv.fr`) | Full and daily incremental dumps of LEGI/JORF/KALI as XML. Authoritative, no key, but consuming LEGI/JORF means rebuilding what Tricoteuses already runs | For KALI only (§3) |
| Légifrance API on PISTE | Official JSON API, point-in-time capable, OAuth2 with account approval. The defensible long-term source for an institutional deployment | No; the adapter boundary allows the swap |

## 3. As built

Adapter: `ingest/src/nomotheca_ingest/countries/fr/`.

**Fetch.** A document is fetched by its DILA id, never by walking the mirror's tree (trap 2 above): `fetcher.dila_json_url` builds the Tricoteuses path from the id, and the JSON is archived as fetched. Ids accepted: `JORFTEXT…`, `LEGIARTI…` (source `FR-LEGI`), `KALITEXT…`, `KALIARTI…` (source `FR-KALI`). A whole code (`LEGITEXT…`) or a whole convention (`KALICONT…`) is refused with a hint. An id the mirror answers 404 fails as such.

**Collective agreements (KALI, ADR 0006).** The Tricoteuses mirror carries JORF and LEGI only, and DILA publishes KALI as dumps. `kali.py` keeps a local copy of the dump tree under `NOMOTHECA_KALI_DIR` (about 1.8 GB; the worker mounts the volume `kali-cache`), brought up to date by `cli kali-sync`, and on its own by an ingest when the copy is more than 12 hours old. Each document is archived as JSON in the Tricoteuses shape, so the LEGI parser and `reparse` apply unchanged.

**Resolve.** There is no free-text citation resolver: the Moulineuse SQL resolver, the local dump and the MCP fallback studied in §2 were not built. `FrResolver` resolves what a reviewer or the scout actually holds:

1. a DILA id, used as it is;
2. a Légifrance ELI URL or a bare NOR (`/eli/arrete/2020/12/28/CCPD2036946A/jo/texte`), which carries no DILA id. `resolve_legifrance_url` tries, in order, our own database (the act may be ingested with its ELI stored), an HTTP request that follows Légifrance's redirect to `/jorf/id/JORFTEXT…`, and a headless browser on a DataDome 403 when the optional `browser` extra is installed. Only the redirect target is read; no page content is parsed or stored (ADR 0002).

Which article to ingest is found upstream: by the scout (web search on the official portals, `scout_sources.py`) and by following the cross-references of the articles already held.

**Parse.** `parser.py` reads the DILA JSON: `DATE_DEBUT`/`DATE_FIN` become the version's validity, `CONTEXTE` the ancestry, `BLOC_TEXTUEL.CONTENU` the text. The `LIENS` are not loaded as relations (only the Irish parsers emit relations today). Légifrance's NOTA application note («applicables à l'imposition des revenus de l'année 2025») is kept as a trailing `NOTA :` paragraph: it is where a consolidated article says which income year it applies to.

**Canary.** `resolver.canary_facts` asserts that the latest version of CGI art. 197 starts on or after 16 February 2025 (the 2025 finance act). `cli canary fr` checks it against the database.

**Guidance.** BOFiP, Cnav and Unédic documents are not acts. They enter as contributed documents of class `guidance`, by a reviewer or by the scout from the publishers listed in `scout_sources.GUIDANCE_PUBLISHERS` (see [CLAUDE.md](CLAUDE.md), "Contributed documents").

**Administrative sources** worth knowing when a value is in no act: BOFiP-Impôts (tax doctrine), the annual décrets and arrêtés in JORF for the SMIC and the social security ceiling (PASS), and the OpenFisca-France parameters as a secondary source that corroborates but is never evidence.

### History

- 8 Jul 2026: source study; Tricoteuses chosen for the pilot.
- Early November 2026: KALI added as source `FR-KALI` (migration 0003, ADR 0006).
- 5 Nov 2026: an empty text gets no chunk; a 404 from the mirror fails as a 404. Before, the scout's ingests of loi 84-53 and of several KALI conventions failed on a (0, 0) chunk or a JSONDecodeError.
- A closed version now ends where a later loaded version begins: a KALI 2019–2023 text over a 2022 amendment, or a LEGI version «jusqu'au 1er janvier 2027» over one in force since 31 Oct 2026, used to break the no-overlap constraint and fail the act.

## 4. What carries over to other countries

Every country has the same triangle — official portal (for people), official bulk data or API (authoritative, heavy), community mirror (convenient, unguaranteed) — and the same two operations, resolve and fetch. Two rules carry over:

1. Never trust a mirror's navigation metadata without a freshness canary anchored to a fact known to have changed.
2. Archive the official identifier (ELI or national id) with every snapshot, so a convenience source can be swapped for the official one without re-citing anything.

The other countries' sources are in their own `<Country>_sources_analysis.md`, and in [EU_sources_survey.md](EU_sources_survey.md) for the member states without an adapter.
