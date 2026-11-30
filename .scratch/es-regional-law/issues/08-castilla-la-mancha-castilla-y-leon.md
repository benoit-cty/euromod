# 08 — Castilla-La Mancha and Castilla y León

Status: ready-for-agent
Type: task (web search and ingest)
Blocked by: 01, 02

Read `../spec.md` first: the loop, the version rule and the rules apply here. Start from issue 02's Answer.

## Castilla-La Mancha (`ES-CM`)

19 parameters not found: 11 no checkable value, 7 not in corpus, 1 only in State law. **Work list: 8.**

Notes:

- Seven values are `not in corpus`. The pipeline named *Decreto 80/2012* (child benefits, DOCM), not in BOE's database.

Official sources:

- DOCM, Diario Oficial de Castilla-La Mancha: `docm.jccm.es`
- BOE, for laws republished there: `boe.es` (search as in the spec)

| Parameter | What it is | EUROMOD 2025 value | Checker now | Found in (if any) | Acts the pipeline named (not held / held) |
|---|---|---|---|---|---|
| `$bchrg_reg42_amt1` | amount1 | 41.22 | not in corpus |  | not held: Decreto 80/2012 |
| `$bchrg_reg42_amt2` |  | 54.96 | not in corpus |  | not held: Decreto 80/2012; held: Ley 17/2010 |
| `$bchrg_reg42_amt4` |  | 82.44 | not in corpus |  | not held: Decreto 80/2012; held: Ley 17/2010 |
| `$bchrg_reg42_amt5` |  | 96.18 | not in corpus |  | held: Ley 17/2010 |
| `$bchrg_reg42_amt6` |  | 109.92 | not in corpus |  | not held: Decreto 80/2012; held: Ley 17/2010 |
| `$bchrg_reg42_amt7` |  | 123.66 | not in corpus |  | held: Ley 17/2010 |
| `$bchrg_reg42_amt8` |  | 137.4 | not in corpus |  | held: Ley 17/2010 |
| `$bchrg_reg42_amt3` |  | 68.7 | only in State law | 4/2023 [preambulo] | held: Ley 17/2010 |

## Castilla y León (`ES-CL`)

14 parameters not found: 12 no checkable value, 2 in region, round number only (check by hand). **Work list: 2.**

Official sources:

- BOCYL, Boletín Oficial de Castilla y León: `bocyl.jcyl.es`
- BOE, for laws republished there: `boe.es` (search as in the spec)

| Parameter | What it is | EUROMOD 2025 value | Checker now | Found in (if any) | Acts the pipeline named (not held / held) |
|---|---|---|---|---|---|
| `$tin_rg41_rate2` | Region Castilla y León: rate 2 | 0.12 | round number only | 5/2024 preámbulo | held: Decreto Legislativo 1/2013 |
| `$tin_rg41_rate3` | Region Castilla y León: rate 3 | 0.14 | round number only | 5/2024 Disposición final tercera | held: Decreto Legislativo 1/2013 |

The sources the pipeline asked for, in full, are in `.scratch/corpus-gaps-20261126/not_found_parameters.csv` (`sources_asked_for`).

## Done when

Every parameter in the work list is `in region` (round numbers checked by hand), or is logged as one of:
- `NOT FOUND ONLINE` (what you searched);
- `VALUE DIFFERS` (the official 2025 value and its source);
- `NOT LEGISLATION` (set by an administrative act you could not find published);
- `ASK` (needs a human).

Then run, for the record:

```bash
.venv/bin/python .scratch/es-regional-law/tools/value_check.py ES-CM
.venv/bin/python .scratch/es-regional-law/tools/value_check.py ES-CL
```

and paste the summary lines under `## Answer`.

## Log

One row per document ingested, and one per parameter given up on.

| Date | Parameter(s) | Document (title) | Route (BOE id / URL) | Kind | valid_from | Job | Units | Outcome |
|---|---|---|---|---|---|---|---|---|
