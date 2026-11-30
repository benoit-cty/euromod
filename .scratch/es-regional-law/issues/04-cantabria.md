# 04 — Cantabria

Status: ready-for-agent
Type: task (web search and ingest)
Blocked by: 01, 02

Read `../spec.md` first: the loop, the version rule and the rules apply here. Start from issue 02's Answer.

## Cantabria (`ES-CB`)

33 parameters not found: 18 in region, round number only (check by hand), 10 no checkable value, 4 in region, 1 only in State law. **Work list: 19.**

Notes:

- Issue 02 pilots this region (child benefits, *Decreto 23/2007*). Start from its Answer and do not repeat its ingests.
- Many `tin_rg13_*` values matched only round numbers, in preambles of older laws. Check that the 2025 scale is held: the pipeline named *Decreto Legislativo 62/2008* (the consolidated regional tax text, held) and the 2024–2025 budget and fiscal-measures laws (*Ley 2/2024*, *Ley 3/2024*, *Ley 2/2025*).

Official sources:

- BOC, Boletín Oficial de Cantabria: `boc.cantabria.es`
- BOE, for laws republished there: `boe.es` (search as in the spec)

| Parameter | What it is | EUROMOD 2025 value | Checker now | Found in (if any) | Acts the pipeline named (not held / held) |
|---|---|---|---|---|---|
| `$bchrg_reg13_lim1` | limit1 | 18001.0 | only in State law | 1/2013 Artículo 96 | not held: Decreto 23/2007 |
| `$bchrg_reg13_amt1` | amount1 | 400.0 | round number only | 9/2017 preámbulo | not held: Decreto 23/2007 |
| `$bchrg_reg13_amt2` |  | 600.0 | round number only | 2/2025 Artículo 62 | not held: Decreto 23/2007 |
| `$bchrg_reg13_amt3` |  | 900.0 | round number only | 11/2022 Disposición adicional cuarta | not held: Decreto 23/2007 |
| `$bchrg_reg13_amt4` |  | 1000.0 | round number only | 2/2025 [preambulo] | not held: Decreto 23/2007 |
| `$bchrg_reg13_amt5` |  | 1500.0 | round number only | 3/2024 preámbulo | not held: Decreto 23/2007 |
| `$bchrg_reg13_amt6` |  | 2000.0 | round number only | Ley 2/2007 Cantabria Artículo 3 | not held: Decreto 23/2007 |
| `$bchrg_reg13_amt7` |  | 3000.0 | round number only | Ley 2/2007 Cantabria Artículo 95 | not held: Decreto 1335/2005 |
| `$bchrg_reg13_lim2` |  | 34000.0 | round number only | 7/2014 Artículo 11 | not held: Decreto 23/2007 |
| `$bchrg_reg13_lim3` |  | 50000.0 | round number only | 9/2017 Artículo 3 | not held: Decreto 23/2007 |
| `$tin_depallrg13_amt2` | Cantabria Family Tax Allowance (Minimo Familiar): amount per dependent parent | 1400.0 | round number only | 2/2023 Artículo 9 | held: Decreto Legislativo 62/2008 |
| `$tin_rg13_rate4` | Region Cantabria: rate 4 | 0.18 | round number only | Ley 2/2007 Cantabria Artículo 18 | held: Decreto Legislativo 62/2008; Ley 10/2013; Ley 6/2015 |
| `$tin_rg13_upthres1` | Region Cantabria: limit 1 | 13000.0 | round number only | 3/2023 Artículo 3 | held: Decreto Legislativo 62/2008; Ley 2/2024 |
| `$tin_rg13_upthres3` | Region Cantabria: limit 3 | 35200.0 | round number only | 3/2023 Artículo 3 | held: Decreto Legislativo 62/2008 |
| `$tin_rg13_upthres4` | Region Cantabria: limit 4 | 60000.0 | round number only | 3/2024 Artículo 46 | held: Ley 5/2011; Decreto Legislativo 62/2008; Ley 3/2023; Ley 3/2024 |
| `$tin_rg13_upthres5` | Region Cantabria: limit 5 | 90000.0 | round number only | 3/2023 Artículo 3 | held: Decreto Legislativo 62/2008; Ley 10/2013 |
| `$tintc_rg13_rent_amt_it` | Cantabria rent tax credit amount it | 300.0 | round number only | Ley 2/2007 Cantabria Artículo 95 | held: Decreto Legislativo 62/2008 |
| `$tintc_rg13_rent_amt_jt` | Cantabria rent tax credit amount jt | 600.0 | round number only | 2/2025 Artículo 62 | held: Decreto Legislativo 62/2008 |
| `$tintc_rg13_rent_lim_it` | Cantabria rent tax credit limit jt | 22000.0 | round number only | 11/2010 Artículo 11 | held: Decreto Legislativo 62/2008; Ley 3/2024 |

The sources the pipeline asked for, in full, are in `.scratch/corpus-gaps-20261126/not_found_parameters.csv` (`sources_asked_for`).

## Done when

Every parameter in the work list is `in region` (round numbers checked by hand), or is logged as one of:
- `NOT FOUND ONLINE` (what you searched);
- `VALUE DIFFERS` (the official 2025 value and its source);
- `NOT LEGISLATION` (set by an administrative act you could not find published);
- `ASK` (needs a human).

Then run, for the record:

```bash
.venv/bin/python .scratch/es-regional-law/tools/value_check.py ES-CB
```

and paste the summary lines under `## Answer`.

## Log

One row per document ingested, and one per parameter given up on.

| Date | Parameter(s) | Document (title) | Route (BOE id / URL) | Kind | valid_from | Job | Units | Outcome |
|---|---|---|---|---|---|---|---|---|
