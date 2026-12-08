# 09 — Madrid, Región de Murcia and Aragón

Status: ready-for-agent
Type: task (web search and ingest)
Blocked by: 01, 02

Read `../spec.md` first: the loop, the version rule and the rules apply here. Start from issue 02's Answer.

## Comunidad de Madrid (`ES-MD`)

16 parameters not found: 10 no checkable value, 3 in region, round number only (check by hand), 3 in region. **Work list: 3.**

Notes:

- The pipeline named *Decreto 1/2022*, *Decreto 19/2022*, *Ley 5/2021* and *Ley 5/2022* once each. Check each against the parameter before ingesting: several look like wrong leads.

Official sources:

- BOCM, Boletín Oficial de la Comunidad de Madrid: `bocm.es`
- BOE, for laws republished there: `boe.es` (search as in the spec)

| Parameter | What it is | EUROMOD 2025 value | Checker now | Found in (if any) | Acts the pipeline named (not held / held) |
|---|---|---|---|---|---|
| `$bchrg_reg30_amt1` |  | 6000.0 | round number only | 9/2024 ANEXO II | not held: Decreto 19/2022; Ley 5/2021 |
| `$bchrg_reg30_lim1` |  | 30000.0 | round number only | 9/2024 Artículo 72 | not held: Decreto 1/2022 |
| `$bchrg_reg30_lim2` |  | 36200.0 | round number only | 3/2008 Artículo 1 | not held: Ley 5/2022 |

## Región de Murcia (`ES-MC`)

11 parameters not found: 10 no checkable value, 1 in region, round number only (check by hand). **Work list: 1.**

Official sources:

- BORM, Boletín Oficial de la Región de Murcia: `borm.es`
- BOE, for laws republished there: `boe.es` (search as in the spec)

| Parameter | What it is | EUROMOD 2025 value | Checker now | Found in (if any) | Acts the pipeline named (not held / held) |
|---|---|---|---|---|---|
| `$tin_rg62_upthres4` | Region Murcia: limit 4 | 60000.0 | round number only | 1/2010 Artículo 1 | held: Decreto Legislativo 1/2010; Ley 3/2025 |

## Aragón (`ES-AR`)

12 parameters not found: 6 only in State law, 3 in region, round number only (check by hand), 1 no checkable value, 1 not in corpus, 1 in region. **Work list: 10.**

Notes:

- Six values are `only in State law`. Aragón's child benefit for multiple births is set by a yearly *Orden* of convocatoria (the pipeline asked for the 2025 one). Find it in the BOA.

Official sources:

- BOA, Boletín Oficial de Aragón: `boa.aragon.es`
- BOE, for laws republished there: `boe.es` (search as in the spec)

| Parameter | What it is | EUROMOD 2025 value | Checker now | Found in (if any) | Acts the pipeline named (not held / held) |
|---|---|---|---|---|---|
| `$tin_rg24_upthres1` | Region Aragon: limit 1 | 13072.0 | not in corpus |  | held: Decreto Legislativo 1/2005; Ley 17/2023 |
| `$bchrg_reg24_lim1` | Limit1 of means-tested child benefit  for multiple birth (Aragón) | 4570.0 | only in State law | 2/2025 Disposición final única |  |
| `$bchrg_reg24_lim2` | Limit2 of means-tested child benefit  for multiple birth (Aragón) | 6280.0 | only in State law | LIRPF Disposición adicional trigésima séptima |  |
| `$bchrg_reg24_lim3` | Limit3 of means-tested child benefit  for multiple birth (Aragón) | 7425.0 | only in State law | BOE-A-2025-5836 ANEXO | not held: Decreto 48/1993 |
| `$bchrg_reg24_lim4` | Limit4 of means-tested child benefit  for multiple birth (Aragón) | 9140.0 | only in State law | BOE-A-2025-5836 ANEXO |  |
| `$bchrg_reg24_lim5` | Limit5 of means-tested child benefit  for multiple birth (Aragón) | 10280.0 | only in State law | 30/2005 Artículo 65 |  |
| `$bchrg_reg24_lim6` | Limit6 of means-tested child benefit  for multiple birth (Aragón) | 11400.0 | only in State law | 35/2015 ANEXO |  |
| `$bchrg_reg24_basic_amt` | Basic amount of means-tested child benefit for multiple birth (Aragón) | 1200.0 | round number only | 10/2015 Artículo 32 |  |
| `$tin_rg24_rate6` | Region Aragon: rate 6 | 0.23 | round number only | Ley 3/2021 Aragón Disposición derogatoria única | held: Decreto Legislativo 1/2005 |
| `$tin_rg24_upthres6` | Region Aragon: limit 6 | 80000.0 | round number only | 8/2022 Artículo 64 | held: Decreto Legislativo 1/2005 |

The sources the pipeline asked for, in full, are in `.scratch/corpus-gaps-20261126/not_found_parameters.csv` (`sources_asked_for`).

## Done when

Every parameter in the work list is `in region` (round numbers checked by hand), or is logged as one of:
- `NOT FOUND ONLINE` (what you searched);
- `VALUE DIFFERS` (the official 2025 value and its source);
- `NOT LEGISLATION` (set by an administrative act you could not find published);
- `ASK` (needs a human).

Then run, for the record:

```bash
.venv/bin/python .scratch/es-regional-law/tools/value_check.py ES-MD
.venv/bin/python .scratch/es-regional-law/tools/value_check.py ES-MC
.venv/bin/python .scratch/es-regional-law/tools/value_check.py ES-AR
```

and paste the summary lines under `## Answer`.

## Log

One row per document ingested, and one per parameter given up on.

| Date | Parameter(s) | Document (title) | Route (BOE id / URL) | Kind | valid_from | Job | Units | Outcome |
|---|---|---|---|---|---|---|---|---|
