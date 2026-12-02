# 07 — Cataluña and Comunitat Valenciana

Status: ready-for-agent
Type: task (web search and ingest)
Blocked by: 01, 02

Read `../spec.md` first: the loop, the version rule and the rules apply here. Start from issue 02's Answer.

## Cataluña (`ES-CT`)

18 parameters not found: 8 no checkable value, 4 in region, 2 only in State law, 2 in region, round number only (check by hand), 2 not in corpus. **Work list: 6.**

Notes:

- The pipeline named *Decreto 151/2009* (child benefits, DOGC); it is not in BOE's database.

Official sources:

- DOGC, Diari Oficial de la Generalitat de Catalunya: `dogc.gencat.cat` (Spanish edition available)
- Portal Jurídic de Catalunya, consolidated law: `portaljuridic.gencat.cat`
- BOE, for laws republished there: `boe.es` (search as in the spec)

| Parameter | What it is | EUROMOD 2025 value | Checker now | Found in (if any) | Acts the pipeline named (not held / held) |
|---|---|---|---|---|---|
| `$bchrg_reg51_lim2` |  | 39838.5 | not in corpus |  | not held: Decreto 151/2009; held: Ley 18/2003 |
| `$bchrg_reg51_lim3` |  | 55773.9 | not in corpus |  | not held: Decreto 151/2009; held: Ley 18/2003 |
| `$bchrg_reg51_amt3` |  | 2448.0 | only in State law | 3/2017 Artículo 27 | held: Ley 18/2003 |
| `$bchrg_reg51_amt4` |  | 3264.0 | only in State law | BOE-A-2025-5836 ANEXO | held: Ley 13/2006 |
| `$bchrg_reg51_lim1` |  | 16000.0 | round number only | 31/2002 Artículo 7 | not held: Decreto 151/2009; held: Ley 18/2003 |
| `$tintc_rg51_mortg_lim_it` | Cataluña mortgage tax credit limit it | 30000.0 | round number only | 24/2010 Artículo único | held: Decreto Legislativo 1/2024; Ley 35/2006 |

## Comunitat Valenciana (`ES-VC`)

18 parameters not found: 12 in region, round number only (check by hand), 4 no checkable value, 2 in region. **Work list: 12.**

Notes:

- Twelve `tin_rg52_*` values matched only round numbers. The Valencian scale is in *Ley 13/1997* (held, 286 versions). Check that a version in force on 1 July 2025 states these numbers; *Ley 5/2025* and *Ley 6/2025* are named as amending it.

Official sources:

- DOGV, Diari Oficial de la Generalitat Valenciana: `dogv.gva.es` (Spanish edition available)
- BOE, for laws republished there: `boe.es` (search as in the spec)

| Parameter | What it is | EUROMOD 2025 value | Checker now | Found in (if any) | Acts the pipeline named (not held / held) |
|---|---|---|---|---|---|
| `$tin_rg52_rate2` | Region Valencia: rate 2 | 0.12 | round number only | 6/2025 preámbulo | held: Ley 13/1997 |
| `$tin_rg52_upthres2` | Region Valencia: limit 2 | 22000.0 | round number only | 13/1997 Artículo 2 | held: Ley 13/1997 |
| `$tintc_rg52_birth_lim2_it` | C. Valenciana birth tax credit lim2 it | 30000.0 | round number only | 5/2025 Artículo 36 | held: Ley 13/1997; Ley 5/2025 |
| `$tintc_rg52_birth_lim2_jt` | C. Valenciana birth tax credit lim2 jt | 47000.0 | round number only | 13/1997 Artículo 4 | held: Ley 13/1997; Ley 5/2025 |
| `$tintc_rg52_largefam_lim1_it` | C. Valenciana large family tax credit lim1 it | 27000.0 | round number only | 13/1997 Artículo 4 | held: Ley 13/1997 |
| `$tintc_rg52_largefam_lim2_it` | C. Valenciana large family tax credit lim2 it | 30000.0 | round number only | 5/2025 Artículo 36 | held: Ley 13/1997 |
| `$tintc_rg52_rent_lim1_jt` | C. Valenciana rent tax credit lim1 jt | 44000.0 | round number only | 13/1997 Artículo 4 | held: Ley 13/1997 |
| `$tintc_rg52_rent_lim2_it` | C. Valenciana rent tax credit lim2 it | 30000.0 | round number only | 5/2025 Artículo 36 | held: Ley 13/1997 |
| `$tintc_rg52_wlbalance_lim1_it` | C. Valenciana work-life balance  tax credit lim1 it | 27000.0 | round number only | 13/1997 Artículo 4 | held: Ley 13/1997 |
| `$tintc_rg52_wlbalance_lim1_jt` | C. Valenciana work-life balance  tax credit lim1 jt | 44000.0 | round number only | 13/1997 Artículo 4 | held: Ley 13/1997 |
| `$tintc_rg52_wlbalance_lim2_it` | C. Valenciana work-life balance  tax credit lim2 it | 30000.0 | round number only | 5/2025 Artículo 36 | held: Ley 13/1997 |
| `$tintc_rg52_wlbalance_lim2_jt` | C. Valenciana work-life balance  tax credit lim2 jt | 47000.0 | round number only | 13/1997 Artículo 4 | held: Ley 13/1997 |

The sources the pipeline asked for, in full, are in `.scratch/corpus-gaps-20261126/not_found_parameters.csv` (`sources_asked_for`).

## Done when

Every parameter in the work list is `in region` (round numbers checked by hand), or is logged as one of:
- `NOT FOUND ONLINE` (what you searched);
- `VALUE DIFFERS` (the official 2025 value and its source);
- `NOT LEGISLATION` (set by an administrative act you could not find published);
- `ASK` (needs a human).

Then run, for the record:

```bash
.venv/bin/python .scratch/es-regional-law/tools/value_check.py ES-CT
.venv/bin/python .scratch/es-regional-law/tools/value_check.py ES-VC
```

and paste the summary lines under `## Answer`.

## Log

One row per document ingested, and one per parameter given up on.

| Date | Parameter(s) | Document (title) | Route (BOE id / URL) | Kind | valid_from | Job | Units | Outcome |
|---|---|---|---|---|---|---|---|---|
