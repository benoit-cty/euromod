# Tiered first call (`WORKFLOW_FIRST_PASS_K`): state on 1 December 2026

Status: needs-triage

The code is on `main` (branch `test-amending-with-anthropic`, merged as pull request #1 on 8 December 2026). The experiment is unfinished: `WORKFLOW_FIRST_PASS_K` stays 0 by default, and `docs/roadmap.md` asks to finish or drop it before the freeze. The agent is at 0.10.4; the runs below were made on 0.9.11.

## Question

Can a first LLM call with fewer extracts, then a second call with the rest, cut tokens without losing accuracy?

## What is built

- Pipeline: `config.first_pass_k` (env `WORKFLOW_FIRST_PASS_K`, 0 = off), `prompts.first_pass_split`, `pipeline.narrow` / `widen` / `_needs_widening`, `ReviewItem.first_pass`, agent 0.9.11. Rules in `Nomoscope-agentic-workflow/CLAUDE.md` ("Tiered evidence is an experiment…").
- Evaluation: `eval.runs.workflow_settings` (knobs recorded, reapplied on `resume`), `nomokrisis-eval compare <run-a> <run-b>` (`compare.py`, `tests/test_compare.py`).
- Tests passed (pipeline 255 + eval 124). One pre-existing failure: `test_the_workflow_weighs_the_keyword_leg_at_half`.

## Results so far (gpt-6-luna, system year 2025, FR panel of 50, scout on)

| | k=0 (A) | k=8 (B) |
|---|---|---|
| right value | 38 | 44 |
| wrong proposal | 3 | 4 |
| not found | 3 | 2 |
| error | 6 (Azure timeouts) | 0 |
| prompt tokens/case (43 cases with tokens) | 73k | 76k (+4%) |

- The "gain" of +6 is mostly A's timeouts: 4 of the 6 gained cases were errors in A. **A must be re-run on those 6 cases before judging accuracy.**
- 49 narrowed, 11 widened (22 %), 38 settled on the first pass.
- Settled cases: 49k vs 56k tokens (−12 %), same calls. Widened cases: 180k vs 139k (+29 %).
- Why so little: retrieval adds on-purpose hits (`located` 20/case, 48k chars; `later_in_year` 4.6/case) that tiering always keeps. Ranked `hybrid` hits are only 13/case, 25k chars. At k=8 the model still saw ~29 extracts and only 7 were withheld.
- Phoenix had been crash-looping since the DB restore (two rows in `alembic_version`); fixed by keeping only head `b109a51ab9b6` (head is `5d472ea4b4be`, it applied itself). Spans are recorded again.

## Runs

Recorded in `eval.runs` of the database they ran against. The dev database did not hold these three run ids on 8 December 2026, so check where they are before `resume`; if they are gone, steps 1–2 below start again as new runs.

| run_id | scope | k | state when the session died |
|---|---|---|---|
| eval-20261201T131545Z-gpt-6-luna-0f5a79 | FR 50 | 0 | status `running`, 49/50 (6 timeouts were deleted and re-run; 1 left) |
| eval-20261201T160018Z-gpt-6-luna-6705b1 | FR 50 | 8 | complete |
| eval-20261201T162004Z-gpt-6-luna-9792ac | IE 50 | 0 | status `running`, 20/50 |
| (IE k=8) | IE 50 | 8 | never started |

Two mock smoke runs (`…T115023Z-extractor-8ae8ac`, `…T115535Z-extractor-b6488f`) are plumbing tests only.

The detached driver `~/nomos-eval-logs/first_pass.sh` and the resume process are no longer running. Logs: `~/nomos-eval-logs/`.

## To continue

```bash
cd Nomokrisis-evaluation_pipeline   # from the repo root
export WORKFLOW_ENCODER=db
# 1. finish the FR baseline (1 case) and the IE baseline (30 cases)
uv run nomokrisis-eval resume eval-20261201T131545Z-gpt-6-luna-0f5a79
uv run nomokrisis-eval resume eval-20261201T162004Z-gpt-6-luna-9792ac
# 2. IE with tiering
WORKFLOW_FIRST_PASS_K=8 uv run nomokrisis-eval run-benchmark IE, --year 2025 \
  --model azure_openai/gpt-6-luna --notes "first-pass comparison, IE 50: k=8"
# 3. compare
uv run nomokrisis-eval compare eval-20261201T131545Z-gpt-6-luna-0f5a79 eval-20261201T160018Z-gpt-6-luna-6705b1
uv run nomokrisis-eval compare eval-20261201T162004Z-gpt-6-luna-9792ac <ie-k8-run-id>
```

Run them one at a time (the scout ingests acts, so parallel runs change each other's corpus). Run from a detached shell (`setsid nohup … &`): runs started from the session died with it twice. A run killed by a crash stays `running` and `resume` continues it.

## Next decisions

1. Noise: two runs of the same code differ by a few cases. Run the FR baseline a second time to size it before trusting ±2 cases.
2. If tiering is to save tokens, also withhold the on-purpose hits that are cross-references or acts implementing a retrieved article (not the later amendments and located articles that guard against a confident wrong answer). Needs a code change and two new panel runs.
3. Gap-fill rounds still send the whole retrieval: a separate change to measure.
4. Default stays 0 until a panel comparison supports changing it. Nothing else to do for the env: `.env` has no `WORKFLOW_FIRST_PASS_K`; the runs above used the host, not the worker.

## Update, 1 Dec 2026 (evening): where the tokens go

Measured on the Phoenix spans already recorded (no new panel run); details in `docs/jrc_models_benchmark.md` §11. Agent 0.10.0.

- Tiering aims at the smaller half. Proposals after a gap-fill round cost more than first proposals (35 % against 31 % of prompt tokens), and 72 % of them end not_found again.
- Decision 3 above is answered: a gap-fill retry cannot read less. 34 % of the retries that find the value cite an extract already read, and no rule tried keeps them.
- Done, outcome-neutral: `schema.LenientOutput` (MiniMax's `"null"` strings cost it 30 % of its proposal tokens in repeated calls) and no critic call on a proposal the mechanical checks refuse (16 % of critic tokens; `WORKFLOW_CRITIC_ON_REFUSED=true` to compare).
- Tested, left off: `WORKFLOW_CRITIQUE_FOCUS` (critic reads a third of the extracts; on a replay of 90 recorded critiques it let through 4 of 34 rejections).
- To do: one panel run on 0.10.x against the last 0.9.x run with `nomokrisis-eval compare`.
