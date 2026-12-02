# 06 — Canarias and Illes Balears

Status: ready-for-agent
Type: task (web search and ingest)
Blocked by: 01, 02

Read `../spec.md` first: the loop, the version rule and the rules apply here. Start from issue 02's Answer.

## Canarias (`ES-CN`)

20 parameters not found: 8 no checkable value, 6 not in corpus, 5 in region, 1 in region, round number only (check by hand). **Work list: 7.**

Notes:

- The Canarias IRPF scale is in *Decreto Legislativo 1/2009* (held). Six values are `not in corpus`, so the 2025 scale was probably changed by a later law (the pipeline names *Ley 5/2024*, held). Check which version of the scale article is held for 1 July 2025.

Official sources:

- BOC, Boletín Oficial de Canarias: `gobiernodecanarias.org/boc`
- BOE, for laws republished there: `boe.es` (search as in the spec)

| Parameter | What it is | EUROMOD 2025 value | Checker now | Found in (if any) | Acts the pipeline named (not held / held) |
|---|---|---|---|---|---|
| `$bsarg_rg70_amt1` | Canarias GMI amount, 1 member family | 658.81 | not in corpus |  | held: Ley 19/2021; Ley 31/2022; Real Decreto-ley 1/2025 |
| `$bsarg_rg70_amt2` | Canarias GMI amount, 2 member family | 856.46 | not in corpus |  | held: Ley 19/2021; Real Decreto-ley 1/2025 |
| `$bsarg_rg70_amt4` | Canarias GMI amount, 4 member family | 1251.75 | not in corpus |  | held: Ley 5/2022; Ley 5/2024; Ley 19/2021 |
| `$bsarg_rg70_amt6` | Canarias GMI amount, 6+ member family | 1449.39 | not in corpus |  | held: Ley 19/2021 |
| `$tintc_rg70_disab_ret_upperlim_jt` | Canarias taxpayer's disability tax credit  limit jt | 61770.0 | not in corpus |  | held: Decreto Legislativo 1/2009; Ley 5/2024 |
| `$tintc_rg70_rent_lim_it` | Canarias rent tax credit limit it | 46455.0 | not in corpus |  | held: Decreto Legislativo 1/2009; Ley 5/2024; Decreto-ley 1/2025 |
| `$tin_rg70_rate1` | Region Canarias: rate 1 | 0.09 | round number only | Ley 5/2022 Canarias [preambulo] | held: Decreto Legislativo 1/2009; Ley 5/2024 |

## Illes Balears (`ES-IB`)

10 parameters not found: 5 not in corpus, 3 no checkable value, 2 only in State law. **Work list: 7.**

Notes:

- Five `bsarg_rg53_*` values (renta social garantizada) are `not in corpus`. They are updated yearly by a resolution of the Conselleria de Asuntos Sociales in the BOIB. *Ley 4/2023* is held but is not where the 2025 amounts are.

Official sources:

- BOIB, Butlletí Oficial de les Illes Balears: `caib.es/eboibfront`
- BOE, for laws republished there: `boe.es` (search as in the spec)

| Parameter | What it is | EUROMOD 2025 value | Checker now | Found in (if any) | Acts the pipeline named (not held / held) |
|---|---|---|---|---|---|
| `$bsarg_rg53_amt1` | Illes Balears GMI amount, 1 member family | 658.81 | not in corpus |  | held: Ley 19/2021 |
| `$bsarg_rg53_amt2` | Illes Balears GMI amount, 2 member family | 856.46 | not in corpus |  |  |
| `$bsarg_rg53_amt3` | Illes Balears GMI amount, 3 member family | 966.75 | not in corpus |  | held: Ley 4/2023; Real Decreto-ley 1/2025; Real Decreto 316/2025 |
| `$bsarg_rg53_amt4` | Illes Balears GMI amount, 4+ member family | 1251.75 | not in corpus |  | held: Ley 4/2023; Real Decreto 316/2025 |
| `$bsarg_rg53_uplim` | Illes Balears GMI upper limit | 1449.39 | not in corpus |  | held: Ley 4/2023; Ley 19/2021 |
| `$tin_perallrg53_amt1` | Illes Balears - Personal Tax Allowance (Minimo Personal) | 6105.0 | only in State law | BOE-A-2025-5836 ANEXO | held: Decreto Legislativo 1/2014; Ley 35/2006 |
| `$tin_perallrg53_amt3` | Illes Balears - Personal Tax Allowance (Minimo Personal): complement for aged > 75 | 1540.0 | only in State law | 3/2017 Artículo 12 | held: Decreto Legislativo 1/2014; Ley 35/2006 |

The sources the pipeline asked for, in full, are in `.scratch/corpus-gaps-20261126/not_found_parameters.csv` (`sources_asked_for`).

## Done when

Every parameter in the work list is `in region` (round numbers checked by hand), or is logged as one of:
- `NOT FOUND ONLINE` (what you searched);
- `VALUE DIFFERS` (the official 2025 value and its source);
- `NOT LEGISLATION` (set by an administrative act you could not find published);
- `ASK` (needs a human).

Then run, for the record:

```bash
.venv/bin/python .scratch/es-regional-law/tools/value_check.py ES-CN
.venv/bin/python .scratch/es-regional-law/tools/value_check.py ES-IB
```

and paste the summary lines under `## Answer`.

## Log

One row per document ingested, and one per parameter given up on.

| Date | Parameter(s) | Document (title) | Route (BOE id / URL) | Kind | valid_from | Job | Units | Outcome |
|---|---|---|---|---|---|---|---|---|
