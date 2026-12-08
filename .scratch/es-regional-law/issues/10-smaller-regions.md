# 10 — Andalucía, Galicia, Extremadura, La Rioja, Asturias, Ceuta, Melilla

Status: ready-for-agent
Type: task (web search and ingest)
Blocked by: 01, 02

Read `../spec.md` first: the loop, the version rule and the rules apply here. Start from issue 02's Answer.

## Andalucía (`ES-AN`)

11 parameters not found: 8 no checkable value, 2 in region, round number only (check by hand), 1 not in corpus. **Work list: 3.**

Notes:

- The pipeline named *Decreto 137/2002* (apoyo a las familias andaluzas).

Official sources:

- BOJA, Boletín Oficial de la Junta de Andalucía: `juntadeandalucia.es/boja`
- BOE, for laws republished there: `boe.es` (search as in the spec)

| Parameter | What it is | EUROMOD 2025 value | Checker now | Found in (if any) | Acts the pipeline named (not held / held) |
|---|---|---|---|---|---|
| `$poanc_rg61_amt1` | Region: Andalusia | 186.45 | not in corpus |  |  |
| `$bchrg_reg61_amt1` | Amount of means-tested child benefit  for children under 3 | 600.0 | round number only | 7/2024 preámbulo | not held: Decreto 137/2002 |
| `$bchrg_reg61_amt2` | Amount of means-tested child benefit for multiple birth | 1200.0 | round number only | 5/2021 Artículo 23 bis | not held: Decreto 137/2002 |

## Galicia (`ES-GA`)

8 parameters not found: 6 no checkable value, 1 in region, round number only (check by hand), 1 in region. **Work list: 1.**

Official sources:

- DOG, Diario Oficial de Galicia: `xunta.gal/diario-oficial-galicia` (Spanish edition available)
- BOE, for laws republished there: `boe.es` (search as in the spec)

| Parameter | What it is | EUROMOD 2025 value | Checker now | Found in (if any) | Acts the pipeline named (not held / held) |
|---|---|---|---|---|---|
| `$bchrg_reg11_lim2` |  | 45000.0 | round number only | Ley 3/2011 Galicia Artículo 111 |  |

## Extremadura (`ES-EX`)

6 parameters not found: 3 no checkable value, 2 in region, round number only (check by hand), 1 only in State law. **Work list: 3.**

Official sources:

- DOE, Diario Oficial de Extremadura: `doe.juntaex.es`
- BOE, for laws republished there: `boe.es` (search as in the spec)

| Parameter | What it is | EUROMOD 2025 value | Checker now | Found in (if any) | Acts the pipeline named (not held / held) |
|---|---|---|---|---|---|
| `$poanc_rg43_amt1` | Region: Extremadura | 265.0 | only in State law | LGSS Artículo 265 | held: Ley 1/2024 |
| `$tintc_rg43_wid_lim_it` | Extremadura widowers tax credit lim1 | 19000.0 | round number only | 1/2024 Disposición final primera | held: Decreto Legislativo 1/2018 |
| `$tintc_rg43_wid_lim_jt` | Extremadura widowers tax credit lim2 | 24000.0 | round number only | 1/2024 Disposición final primera | held: Decreto Legislativo 1/2018; Ley 1/2025 |

## La Rioja (`ES-RI`)

5 parameters not found: 5 no checkable value. **Work list: 0.**

Official sources:

- BOR, Boletín Oficial de La Rioja: `web.larioja.org/bor`
- BOE, for laws republished there: `boe.es` (search as in the spec)

Nothing to ingest from the checker's list; see the notes.

## Asturias (`ES-AS`)

4 parameters not found: 4 no checkable value. **Work list: 0.**

Official sources:

- BOPA, Boletín Oficial del Principado de Asturias: `sede.asturias.es/bopa`
- BOE, for laws republished there: `boe.es` (search as in the spec)

Nothing to ingest from the checker's list; see the notes.

## Ceuta (`ES-CE`)

12 parameters not found: 10 no checkable value, 2 only in State law. **Work list: 2.**

Notes:

- Ceuta and Melilla have no regional IRPF scale of their own (the State's applies, with a 60 % deduction). Most of their parameters are `no checkable value` or `only in State law`, which is expected. Spend little time here: check the two `only in State law` items and log the rest as expected.

Official sources:

- BOCCE, Boletín Oficial de la Ciudad de Ceuta: `ceuta.es`
- BOE, for laws republished there: `boe.es` (search as in the spec)

| Parameter | What it is | EUROMOD 2025 value | Checker now | Found in (if any) | Acts the pipeline named (not held / held) |
|---|---|---|---|---|---|
| `$bsarg_rg63_basic_amt` | Ceuta: GMI basic amount | 600.0 | only in State law | LGSS Artículo 269 |  |
| `$bsarg_rg63_up_lim` | Ceuta: GMI upper limit | 760.0 | only in State law | LIRPF Disposición adicional quincuagésima tercera |  |

## Melilla (`ES-ML`)

8 parameters not found: 8 no checkable value. **Work list: 0.**

Official sources:

- BOME, Boletín Oficial de la Ciudad de Melilla: `bomemelilla.es`
- BOE, for laws republished there: `boe.es` (search as in the spec)

Nothing to ingest from the checker's list; see the notes.

The sources the pipeline asked for, in full, are in `.scratch/corpus-gaps-20261126/not_found_parameters.csv` (`sources_asked_for`).

## Done when

Every parameter in the work list is `in region` (round numbers checked by hand), or is logged as one of:
- `NOT FOUND ONLINE` (what you searched);
- `VALUE DIFFERS` (the official 2025 value and its source);
- `NOT LEGISLATION` (set by an administrative act you could not find published);
- `ASK` (needs a human).

Then run, for the record:

```bash
.venv/bin/python .scratch/es-regional-law/tools/value_check.py ES-AN
.venv/bin/python .scratch/es-regional-law/tools/value_check.py ES-GA
.venv/bin/python .scratch/es-regional-law/tools/value_check.py ES-EX
.venv/bin/python .scratch/es-regional-law/tools/value_check.py ES-RI
.venv/bin/python .scratch/es-regional-law/tools/value_check.py ES-AS
.venv/bin/python .scratch/es-regional-law/tools/value_check.py ES-CE
.venv/bin/python .scratch/es-regional-law/tools/value_check.py ES-ML
```

and paste the summary lines under `## Answer`.

## Log

One row per document ingested, and one per parameter given up on.

| Date | Parameter(s) | Document (title) | Route (BOE id / URL) | Kind | valid_from | Job | Units | Outcome |
|---|---|---|---|---|---|---|---|---|
