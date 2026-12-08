# LLM providers and configuration

How a model string reaches a provider, what each provider needs, and how the
configuration is read. The rules an agent must not break are in the root
[CLAUDE.md](../CLAUDE.md); this page holds the detail and the reasons.

Code: [nomos-llm/src/nomos_llm/providers.py](../nomos-llm/src/nomos_llm/providers.py)
(provider access) and `nomos_llm/env.py` (the one `.env` loader).
`nomoscope_workflow.llm` re-exports the package and adds the proposal and critique
steps. The ingest translator uses `nomos_llm` alone. `nomokrisis_eval` goes through
the workflow.

## 1. Model strings

A model is a provider-prefixed string.

| Prefix | Provider |
|---|---|
| `anthropic/…` | Anthropic |
| `openai/…` | OpenAI |
| `azure_openai/…` | Azure OpenAI; the name after the slash is the deployment |
| `openrouter/…` | OpenRouter |
| `together/…` | Together |
| `jrc/…` | GPT@JRC, JRC's own OpenAI-compatible gateway (`JRC_LLM_BASE_URL`, `JRC_LLM_API_KEY`) |
| `mock/…` | no key: demos and deterministic tests |
| `<name>/…` | any OpenAI-compatible endpoint declared in `.env` |

`jrc/` is a distinct prefix on purpose: a run on the internal gateway must never be
confused with OpenAI proper when models are compared.

Nothing in the pipeline knows the provider. Endpoint flexibility is a contractual
requirement: Activity 5 compares several LLMs.

### Declaring an endpoint without code

`<NAME>_LLM_BASE_URL` in `.env` declares the prefix `<name>/`
(`providers.declared_endpoint`). Optional companions:

- `<NAME>_LLM_API_KEY`
- `<NAME>_LLM_RESPONSES_MODELS`: a regex of the models served through the Responses API
- `<NAME>_LLM_MAX_RETRIES`

`jrc/` is one such endpoint, with GPT@JRC's routing as its default.

### Models that cannot be called

The worker logs, at startup and whenever the file changes, each published model
that cannot be called: a missing key, an undeclared prefix (`providers.model_problem`).

## 2. Who holds keys and who picks a model

Keys exist on the worker only. An analyst picks from the list the worker publishes
(`ops.worker_models`, from `WORKER_MODELS`) and never types a model string or holds
a key.

`WORKFLOW_MODEL` is the one default. `WORKFLOW_CRITIQUE_MODEL`, `EVAL_BUILDER_MODEL`
and `EUROMOD_TRANSLATE_MODEL` fall back to it. `EVAL_CRITIQUE_MODEL` unset means the
model under test judges itself. The worker publishes `WORKFLOW_MODEL` first, then
`WORKER_MODELS`, as the pickers' list.

No refusal fallback is configured, on purpose: a silent switch to another model
would break the rule that the string says which model answered.

## 3. Provider quirks

`providers.model_settings` is the one place request settings are built.

### Azure OpenAI

- For `azure_openai/<name>` the name after the slash **is** the deployment.
  `AZURE_OPENAI_DEPLOYMENT` is only a default for a bare `azure_openai`, never an
  override.
- It used to be an override. Every `azure_openai/*` run between 5 August and
  8 September 2026 (terra, nano-2, Mistral, DeepSeek, sol…) silently ran on the
  `gpt-5.6-luna` deployment, the judge included. Those runs are void as model
  comparisons.
- Deployments named `gpt-*` or `o<digit>…` go through the **Responses API**
  (`providers.uses_responses_api`). On `/chat/completions` gpt-6-luna refuses
  function tools while reasoning, and structured output is a function tool. On
  `/responses` it refuses `temperature`, so `model_settings` drops it there.
- Other Azure deployments (Mistral, DeepSeek) stay on chat completions.

### GPT@JRC (`jrc/`, `https://api-gpt.jrc.ec.europa.eu/v1`)

- Its GPT models are Azure deployments behind the gateway. They answer 404 on
  `/chat/completions`, so `jrc/gpt-*` and `jrc/o<digit>…` go to `/responses`
  (since 25 November 2026).
- The open-weight models it hosts stay on chat completions. `gpt-oss-120b` is one
  of them, despite the name.
- As told by JRC on 8 December 2026: the gateway now offers GLM-5.3-Flash and
  Qwen3.8-27B-FP8, and MiniMax will be removed.

### Anthropic (`anthropic/claude-sonnet-5-5`, `anthropic/claude-haiku-5-5`)

The current Claude models need three things pydantic-ai 2.47 does not all know
(26 November 2026):

- **No `temperature`.** Haiku 5.5 answers 400 «`temperature` is deprecated for this
  model». See `providers.accepts_temperature`.
- **No forced tool call** on Sonnet 5.5, Opus 5.5 and Fable 5.1+: «tool_choice:
  type "tool" and "any" are not supported for this model». `get_model` says so in
  the model's profile, so the output tool is asked with `tool_choice: auto`.
  Native structured output is not an alternative: the API answers «Schema is too
  complex» to `ProposalDraft`.
- **Room to think.** These models think by default and the thinking counts against
  `max_tokens`. Their cap is `ANTHROPIC_THINKING_MAX_TOKENS` (20 000, about the most
  the Anthropic SDK lets a non-streaming request ask for). Older models keep 8 000.

### OpenRouter

- Requests carry `max_tokens` = `ROUTED_MAX_TOKENS` (16 384). Without it a fallback
  provider budgets the prompt against its own huge output reservation: GMICloud
  refused 88k-token MiniMax M2.7 prompts, 14 crashes in the 14 November 2026
  Lithuanian benchmark.
- A model listed in `CONTEXT_WINDOWS` gets its retrieved chunks trimmed to fit
  (`prompts.fit_hits`): lowest-ranked hybrid hits first, never a chunk the proposal
  cites. An unlisted model is never trimmed.

## 4. Checking which model really answered

`eval.runs` records `resolved_model` and `resolved_critique_model`. Before comparing
two runs as two models, check that those differ and that Phoenix's LLM spans
(`attributes->'llm'->>'model_name'`) agree.

Model comparison results: [jrc_models_benchmark.md](jrc_models_benchmark.md).

## 5. One config file: the repo-root `.env`

Template: [.env.example](../.env.example). Every package's `load_config()` reads the
repo-root `.env` and no other. The process environment wins. If keys live elsewhere:
`set -a; source path/to/.env; set +a` before the command.

### How the worker follows the file

The worker container starts with the file through `env_file` and also mounts it
read-only at `/app/.env`. `nomergon serve` re-reads it for every new job and
republishes `ops.worker_models` within a poll interval when the models change
(`nomergon/settings.py`). A new key, model or endpoint needs no restart, and no job
in flight is killed.

What follows the file is decided at startup:

- A key whose value in the container environment then equalled the file's follows
  the file.
- A key the compose `environment:` set otherwise keeps the container's value
  (`PHOENIX_COLLECTOR_ENDPOINT` → `phoenix`, `WORKER_DATABASE_URL`).

`WORKER_*` settings (except `WORKER_MODELS`) and the database URLs shape the worker
process itself. They need `make worker-restart`, which recreates the worker alone
(`--no-deps`). Without `--no-deps` Postgres restarts and kills a running job.

A tool that replaces the file instead of editing it (`sed -i`) leaves the
single-file mount on the old copy. `make status` compares the two.

A code change needs `make worker-update`. The image installs the locked dependencies
before it copies the workspace's source, so it rebuilds in about a minute
(`.dockerignore` keeps the 4 GB of the rest of the checkout out of the build
context).

### Changing the LLM connection from the apps

The apps can change the LLM connection while everything runs
([ADR 0004](adr/0004-model-access-lives-only-in-a-worker-fed-by-a-postgres-job-table.md),
amended 26 November 2026).

- The ribbon's *LLM settings* dialog exists in both apps
  (`shared/components/LlmSettingsDialog.svelte`, `ui/src-tauri/src/llm_settings.rs`).
- It saves the roles' models, `WORKER_MODELS` and an endpoint's
  `<NAME>_LLM_BASE_URL` / `_RESPONSES_MODELS` / `_MAX_RETRIES` into
  `ops.llm_settings`, only through `ops.set_llm_settings`. Any reviewer may call it.
  Each change is audited in `ops.llm_setting_changes`. A key or any other setting is
  refused.
- The worker reads the table every poll and lays it over the `.env` for each new job
  (`settings.apply_overrides`). An app setting wins, with one exception: the address
  of an endpoint whose `_LLM_API_KEY` is in the `.env` stays the `.env`'s, so a login
  cannot send a key elsewhere.
- The worker publishes what the dialog shows: `ops.worker_models.problem` (why a
  model cannot be called) and `ops.workers.llm_settings` (the `.env`'s overridable
  values, the keyed endpoints, the app settings it ignores).
- `settings.override_problem` mirrors `ops.llm_setting_problem`; a DB smoke test
  compares them.
- An emptied field goes back to the `.env`.

### Settings not in `.env.example`

`.env.example` lists most knobs, not all. Known ones read by the code or the compose
file but absent from the template: `EVAL_CONCURRENCY`, `NOMOTHECA_KALI_DIR`,
`COMPOSE_PROFILES`, `WORKFLOW_SCOUT_MAX_ROUNDS`, `EVAL_DATABASE_URL`,
`EVAL_PHOENIX_PROJECT`, and the MCP server's `NOMOS_DATABASE_URL` / `NOMOS_MCP_*`
(see [mcp-server/README.md](../mcp-server/README.md)).
