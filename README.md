# Nómos

**From the law to EUROMOD parameters: an AI proposes, quoting the law word for word, and an
analyst decides.**

Nómos is a prototype built for JRC.B.2 (Fiscal Policy Analysis Unit, Seville) under an expert
contract, July to December 2026. It partly automates the yearly update of
[EUROMOD](https://euromod-web.jrc.ec.europa.eu/), the EU tax-benefit microsimulation model.


![Nómos screenshot](docs/screenshots/2026-12-15-homepage.png)

## Goal

Each year the EUROMOD country teams read the new finance acts, decrees and codes in their own
language and type the changed figures (tax bands, benefit amounts, contribution rates) into the
parameter files: about 17 000 parameters over 27 countries, with no recorded link from a
parameter to the article it comes from.

For one parameter and one system year, Nómos finds the value in the law and proposes it with
the article that states it.

- **A person decides.** The system proposes, an analyst accepts or rejects. Nothing is written
  into EUROMOD files: accepted values are exported as a change set per country.
- **Every proposal carries a verbatim quote**, checked character for character against the
  stored text. A proposal that cannot be traced to the law is refused by code, not by a model.
- **It is measured.** A validation dataset and KPIs, scored by deterministic code (no LLM
  judge), across countries and across models.
- **Any model.** Nothing in the pipeline is based on a specific provider.

Five pilot countries have parameters, golden cases and benchmarks: France, Spain (with its
regions), Ireland, Lithuania and the Netherlands. Estonia, Finland and Italy have a corpus only.

What it is not: an automatic update, a general document RAG, or a complete law database. Some
parameters are not in any act (they come from the national team or are derived by the model),
and the corpus holds what the EUROMOD parameters need, so "not found" can mean "not ingested".

## Architecture

![Nómos architecture](docs/nomos-architecture-light.png)

One PostgreSQL database (pgvector) that everything reads and writes, one worker that executes
every job, and two desktop applications that execute nothing.

```mermaid
flowchart LR
    law[Official legal portals] -->|ingest| db[(PostgreSQL + pgvector)]
    euromod[EUROMOD parameter export] -->|load| db
    db --> wf["Workflow: frame → retrieve → propose → critique → diff → enqueue"]
    wf -->|proposal + verbatim quote| db
    db <-->|review, accept or reject| ui[Review application]
    ui -->|change set| out[EUROMOD]
    db --> ev[Evaluation: golden set, benchmarks]
```

| Codename | Folder | What it is |
|---|---|---|
| **Nomotheca**, "the law library" | [Nomotheca-RAG/](Nomotheca-RAG/) | Legislation database and its ingestion: fetch, snapshot, parse, chunk, embed (BGE-M3), translate. A shared core and one adapter per country. Texts are held by version with their dates in force. (Activity 2) |
| **Nomoscope**, "the law examiner" | [Nomoscope-agentic-workflow/](Nomoscope-agentic-workflow/) | The agentic workflow, a fixed pipeline with two LLM steps (propose, critique), and the two desktop applications (Tauri + Svelte): review and RAG chat. (Activity 3) |
| **Nomokrisis**, "the judgment of the law" | [Nomokrisis-evaluation_pipeline/](Nomokrisis-evaluation_pipeline/) | Evaluation: runs the workflow over a golden set and blind benchmarks, and scores it with deterministic code. (Activity 4) |
| **Nomergon**, "the work of the law" | [Nomergon-worker/](Nomergon-worker/) | The worker: the only process with model keys, the GPU and internet access. Work is a row in a job table. |
| | [mcp-server/](mcp-server/) | MCP server for an analyst's own assistant: search the corpus, list parameters, submit a finding as a pending proposal. |
| | [nomos-llm/](nomos-llm/) | Provider access for every LLM call (Anthropic, Azure OpenAI, OpenRouter, the JRC gateway, any OpenAI-compatible endpoint). |

Every LLM call is traced in Arize Phoenix.

## What it looks like

**Review**: each proposal next to the value EUROMOD holds and the law extract that supports it.

![Review page](docs/screenshots/Screenshot%20From%202026-11-10%2018-57-00.png)

**Legislation search**: the corpus as of a date, in the original language.

![Legislation search](docs/screenshots/Screenshot%20From%202026-11-10%2019-00-36.png)

**RAG chat**: ask the law a question and get verified quotes.

![RAG chat](docs/screenshots/Screenshot%20From%202026-11-10%2016-15-35.png)

More in [docs/screenshots/](docs/screenshots/) and in the
[90-second video](docs/2026-09-23-euromod_parameters_in_90s.mp4).

## Results

The share of parameters the workflow updates on its own, from EUROMOD 2024 to 2025, by model:

![Ready to accept, by model](docs/jrc_summary_simple.svg)

### How the evaluation dataset is built

The task is the yearly update itself, done blind: the workflow is given a parameter with
EUROMOD's value for 2024 and must propose the value for 2025. The ground truth is the value
EUROMOD holds for 2025, typed by the national team. Nothing is labelled for the occasion, so
every parameter of a country can be a test case.

Models are compared on the **panel**: 250 parameters, 50 from each of the five pilot countries.

- **Stratified.** Each country's 50 keep that country's own mix of changed, unchanged and new
  parameters, so the panel score estimates the score on the whole country.
- **Legislative parameters only in the score.** The few parameters that come from the national
  team and not from an act are left out of the percentages.

A proposal is **ready to accept** when it has the right value and a quote found word for word
in the law. It is a **wrong proposal** when a different value passed every check. Everything
else is left to the analyst. The scoring is code, with no LLM judge.

Two other datasets exist: the golden set (113 parameters a person verified against the law,
used as a regression test) and the country benchmark (every parameter of one country: France
345, Lithuania 117). 

![evaluation overview](docs/nomos-evaluation-overview.svg)

### Why these models

- **OpenAI GPT is the baseline** because the contractor has free credits for it. It is the
  model the workflow was developed with, and JRC will not use it in production.
- **The other models are open-weight models that JRC can deploy on its own infrastructure.**
  They were chosen on published specifications: open weights, a licence a public body can
  use, a context window of 200k tokens or more, tool calling, and a hosting footprint no
  larger than the model JRC already served (MiniMax M2.7). Qwen3.8-27B fits on one GPU.

The open-weight models were called through OpenRouter, since the contractor has no access to
the JRC network: no run was made on JRC hardware, and speed there is not measured.

One run per model: gaps of a few points are inside the run-to-run variation. The score depends
more on the country than on the model, because the low scores come from the corpus (no
consolidated Irish text, missing regional acts in Spain). Details, run ids and per-country
tables are in [docs/jrc_models_benchmark.md](docs/jrc_models_benchmark.md).

## Quick start

```sh
cp .env.example .env        # set the keys the worker needs
make up-gpu                 # Postgres + pgAdmin + Phoenix + the worker (make up-cpu without a GPU)
make update COUNTRY=FR YEAR=2025 MODEL=mock/extractor   # a run with the mock model, no key needed
make ui                     # review application
make rag-ui                 # RAG chat
```

`make` alone lists every command. The containers run on Podman ([docs/podman.md](docs/podman.md))
or Docker ([docs/docker.md](docs/docker.md)). `podman-compose down -v` deletes the database:
see [docs/backup.md](docs/backup.md) first.

## Documents

| Topic | Document |
|---|---|
| Glossary | [CONTEXT.md](CONTEXT.md), [docs/vocabulary.md](docs/vocabulary.md) |
| Parameter format | [Param_Schema/parameter_report.md](Param_Schema/parameter_report.md) |
| Legislation database and RAG | [Nomotheca-RAG/RAG_architecture_and_implementation.md](Nomotheca-RAG/RAG_architecture_and_implementation.md) |
| Workflow and applications | [docs/03_activity3_agentic-workflow.md](docs/03_activity3_agentic-workflow.md), [Nomoscope-agentic-workflow/README.md](Nomoscope-agentic-workflow/README.md) |
| Evaluation | [docs/04_activity4_validation.md](docs/04_activity4_validation.md), [evaluation overview](docs/nomos-evaluation-overview.svg) |
| Model comparison | [docs/jrc_models_benchmark.md](docs/jrc_models_benchmark.md) |
| Worker | [Nomergon-worker/README.md](Nomergon-worker/README.md) |
| MCP server | [mcp-server/ARCHITECTURE.md](mcp-server/ARCHITECTURE.md), [docs/mcp-claude.md](docs/mcp-claude.md) |
| LLM providers and configuration | [docs/llm-providers.md](docs/llm-providers.md) |
| Deployment at JRC | [docs/it_needs_for_deployment.md](docs/it_needs_for_deployment.md) |
| Audits | [docs/security_audit.md](docs/security_audit.md), [docs/code_audit.md](docs/code_audit.md) |
| Developer guide (commands, tests, rules) | [CLAUDE.md](CLAUDE.md) |

## Licence

EUPL v1.2 ([LICENSE](LICENSE)).
