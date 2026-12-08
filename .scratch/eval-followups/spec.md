# Follow-ups from the benchmark reviews of November 2026

Status: needs-triage
Created: 2026-12-08

What the three run reviews of the first phase left open, after everything they recommended that is now in the code was
removed: the FR benchmark of 3–7 November, the first LT benchmark of 8 November, and the corpus-gap analysis of
26 November (`.scratch/corpus-gaps-20261126/`). The reviews themselves are in git history
(`.scratch/eval-review-20261105-fr-benchmark/`, `.scratch/eval-review-20261108-lt-benchmark/`, deleted on 8 December).
The golden-set review of 8 September left nothing open: Irish revised acts, the Dutch Staatscourant amounts, the
keyword weighting and the re-verification of the golden cases are all done.

Each item was checked on 8 December 2026 against the code and the dev database; where the latest run is older than the
current agent (0.10.4), the issue says so. Measured results are in `docs/jrc_models_benchmark.md`.

## Issues

| # | Issue | Who |
|---|---|---|
| 01 | France: what the benchmark left open | human first (two decisions), then agent |
| 02 | Lithuania: decisions the benchmark left open | human first, then agent |
| 03 | Corpus gaps with no ticket | triage |
