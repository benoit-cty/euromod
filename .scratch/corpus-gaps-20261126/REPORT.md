# Parameters the system could not find a source for, and what each one asked for

Status: needs-triage

26 November 2026. Database: `nomos-core` on the shared server. Read-only analysis; nothing was changed.
Spain's regional gaps are worked in `.scratch/es-regional-law/`; the gaps with no ticket are `.scratch/eval-followups/issues/03-corpus-gaps-without-a-ticket.md`.

## What this is

The 397 parameters whose **latest outcome is "not found"**, with the sources the system said it needed for each. Use it to decide what to ingest next.

- **Where the outcomes come from:** the review queue, and benchmark runs since 1 November 2026 with `gpt-6-luna` or `gpt-6.1-sol` (system year 2025). For each parameter the more recent of the two counts.
- **"Sources asked for"** is the text the pipeline's scout step wrote during the run, in its own words. It can be wrong: it sometimes asks for an act that does not exist.
- **"In the corpus"** is an automatic match on the act's number or title, any version. It does not check that the needed article or the needed date is held. French code articles are the exception: they are matched article by article. A few verdicts were set by hand and carry a note.
- **Only parameters that were run appear.** Coverage differs a lot by country (table below).

Files next to this report: `not_found_parameters.csv` (one row per parameter, every source asked for, untruncated) and `acts_named.csv` (every act named, whether it is in the corpus, and which parameters name it).

## Update, 26 November 2026: what was ingested after this list was made

Nine acts were added through the worker's `ingest` jobs (existing BOE and Irish adapters), then embedded (1,761 passages):

| Act | Region | Official id | Provisions | Versions |
|---|---|---|---|---|
| Decreto Foral Legislativo 4/2008 (Navarra's consolidated income-tax law) | Navarra | BON-n-2008-90013 | 240 | 589 |
| Ley 17/2017, Código tributario de Cataluña | Cataluña | DOGC-f-2017-90436 | 198 | 229 |
| Ley 16/2010, de servicios sociales | Castilla y León | BOE-A-2011-402 | 170 | 183 |
| Ley 7/2009, de Servicios Sociales | La Rioja | BOE-A-2010-658 | 158 | 144 |
| Ley 18/2003, de Apoyo a las Familias | Cataluña | BOE-A-2003-15896 | 75 | 83 |
| Ley 9/2006, Tributaria de Canarias | Canarias | BOE-A-2007-3699 | 69 | 88 |
| Real Decreto-ley 16/2014 (Programa de Activación para el Empleo) | National | BOE-A-2014-13249 | 23 | 44 |
| National Training Fund Act 2000 (Revised) | Ireland | 2000/act/41/revised | 12 | 12 |
| Ley 1/2014, de perros de asistencia (not relevant, see note) | Illes Balears | BOE-A-2014-3754 | 47 | 47 |

Notes:

- **The Balearic Ley 1/2014 is not relevant.** One parameter named a 'Ley 1/2014' amending the Balearic tax text; the act with that number is about assistance dogs. It is genuine law and harmless, but useless here.
- **BOE marks Cataluña's Ley 18/2003 as 'Desactualizado'**: its consolidated text may not include the latest amendments.
- **Not ingested, because BOE's database does not hold them:** the three Basque *normas forales* (33/2013, 13/2013, 3/2014), Cantabria's Decreto 23/2007, País Vasco's Decretos 30/2015 and 27/2023, Castilla-La Mancha's Decreto 80/2012, Cataluña's Decreto 151/2009, Andalucía's Decreto 137/2002 and the other regional decrees in the table below. They need to be contributed as documents with a URL and a validity date. Bizkaia's published consolidated text is dated 1 January 2026, so it would not serve system year 2025.
- **Not ingested, no source:** a current text of Ireland's Taxes Consolidation Act 1997.
- **Not ingested, by design:** the 2021 wording of Lithuania's income tax law (the adapter keeps versions from 2022, `EUROMOD_WINDOW_START`).
- **Not ingested, needs article ids:** France's Code de la sécurité sociale art. R821-2 and D834-1.

## Summary

| Country | Parameters | Examined | Not found | Missing act ingested since, re-run needed | Names an act not in the corpus | Act held, needed version missing | Every act named is in the corpus | Names no act | Not legislation |
|---|---|---|---|---|---|---|---|---|---|
| Spain | 1219 | 930 | 304 | 19 | 52 | 0 | 155 | 27 | 51 |
| France | 730 | 356 | 30 | 0 | 4 | 0 | 18 | 6 | 2 |
| Ireland | 582 | 56 | 21 | 1 | 0 | 5 | 11 | 0 | 4 |
| Lithuania | 152 | 117 | 8 | 0 | 0 | 2 | 3 | 2 | 1 |
| Netherlands | 528 | 154 | 34 | 0 | 0 | 0 | 28 | 0 | 6 |
| **All** | 3211 | 1613 | 397 | 20 | 56 | 7 | 215 | 35 | 64 |

How to read the six groups:

- **Missing act ingested since, re-run needed:** the act it named was added to the corpus on 26 November 2026 (see the update above). The parameter still counts as not found until it is run again.
- **Names an act that is not in the corpus:** the clearest ingestion candidates.
- **Act held, needed version missing:** the act is there, but not as it read on the date needed. Set by hand, so only the cases I checked are counted; more may be hidden in the next group.
- **Every act it names is in the corpus:** ingesting more will probably not fix these; the problem is in finding or deriving the value, or the needed version is missing.
- **Names no act:** the system described what it was looking for but could not name it. Often a yearly regional order or resolution.
- **Not legislation:** EUROMOD's own conventions (for example unused tax-bracket slots), statistics, or administrative schemes.

## Acts named most often that are not in the corpus

| Country | Region | Act | Parameters naming it |
|---|---|---|---|
| ES | País Vasco | Norma Foral 33/2013 | 18 |
| ES | País Vasco | Norma Foral 13/2013 | 17 |
| ES | País Vasco | Norma Foral 3/2014 | 17 |
| ES | Cantabria | Decreto 23/2007 | 9 |
| ES | País Vasco | Decreto 30/2015 | 4 |
| ES | Castilla-La Mancha | Decreto 80/2012 | 4 |
| ES | Cataluña | Decreto 151/2009 | 4 |
| ES | País Vasco | Decreto 27/2023 | 3 |
| ES | Andalucía | Decreto 137/2002 | 2 |
| FR | — | Code de la sécurité sociale, art. R821-2 | 1 |
| FR | — | Code de la sécurité sociale, art. D834-1 | 1 |

Spanish acts named by a single parameter are in `acts_named.csv`. Two notes on this table:

- Ireland's Taxes Consolidation Act 1997 does not appear because it *is* in the corpus, but only as enacted in 1997 (counted under "needed version missing"). 5 Irish parameters need its current text.
- The three Basque *normas forales* (33/2013 Álava, 13/2013 Bizkaia, 3/2014 Gipuzkoa) are named together by the same parameters.

## Documents the system tried to ingest during these runs and failed

| Country | Failure | Document | Parameters affected |
|---|---|---|---|
| ES | embeddings build failed | — | 8 |
| ES | ingest failed | — | 1 |
| FR | ingest failed | `JORFTEXT000051168090` | 1 |
| IE | web search unavailable (Tavily limit) | — | 2 |
| LT | ingest failed | `0e9b972180d211ef84ff9693ecd03ff5/asr` | 1 |
| LT | ingest failed | `0eccee1365fc11efad96fef38de4d94a/asr` | 1 |
| LT | ingest failed | `10464950a98d11f09acade6e6b5e7456/asr` | 1 |
| LT | ingest failed | `16b6df20761e11e8a76a9c274644efa9/asr` | 1 |
| LT | ingest failed | `459ed7900d1a11ea8649a5fd254c4864/asr` | 1 |
| LT | ingest failed | `46060d509f1711ee8172b53a675305ab/asr` | 1 |
| LT | ingest failed | `47e3e8704ead11ec86bdcb0a6d573b32/asr` | 1 |
| LT | ingest failed | `53a7d010a90611f09acade6e6b5e7456/asr` | 1 |
| LT | ingest failed | `5c671151173811eea9b3de7dd350a34e/asr` | 1 |
| LT | ingest failed | `6768b5401ff711eaadfcfdb735b57421/asr` | 1 |
| LT | ingest failed | `948cf420b68011f09105e65d686755d5/asr` | 1 |
| LT | ingest failed | `b4d7b6422f1111efb121d2fe3a0eff27/asr` | 1 |
| LT | ingest failed | `c08fb2427b6b11e89188e16a6495e98c/asr` | 1 |
| LT | ingest failed | `c65aa612c5d911f08962cdb35f3f1615/asr` | 2 |
| LT | ingest failed | `d61544101d4e11e4988dd8c7447f8ac5/asr` | 1 |
| LT | ingest failed | `f6d5529021d911efb121d2fe3a0eff27/asr` | 1 |

## The full list

The per-parameter listing (397 parameters, by country, region and policy) is `not_found_parameters.csv` beside this file: one row per parameter with every source asked for, untruncated.
