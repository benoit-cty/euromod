---
status: accepted
date: 2026-07-21
---

# Arize Phoenix is the observability backend

Every run of the agentic workflow and every chat turn is a pipeline with LLM steps, not a
free-roaming agent. We need one trace per run with nested spans (retrieval, proposal, critique,
routing), token counts per call, and the same tracing whatever the provider, because the contract
compares several models.

We decided to trace with **Arize Phoenix**, through plain OpenTelemetry (OpenInference) spans.
Phoenix runs as one container of the compose stack and stores its traces in the `phoenix`
database of the same Postgres. The exporter address is `PHOENIX_COLLECTOR_ENDPOINT`;
`WORKFLOW_TRACING` turns tracing off. Mock runs are traced like real ones.

Phoenix is the observation layer only:

- **Evaluation runs are rows**, not Phoenix experiments. The golden set, the run settings and the
  scores live in the `eval` schema, keyed by model and prompt version. Phoenix's datasets and
  experiments are deliberately not used.
- **Ingestion is not traced in Phoenix.** It has almost no LLM in it and has its own record:
  `fetch_runs`, the append-only `fetch_snapshots`, the canaries.
- **Prompts are versioned in the code** (`PROMPT_VERSION`) and tagged onto traces, not authored in
  Phoenix.
- The environmental-impact report (`impact` job) and the debugging of a `not_found` run read the
  spans straight from the `phoenix` database.

## Considered options

| | Langfuse | Arize Phoenix | Laminar | Helicone |
|---|---|---|---|---|
| Licence | MIT (self-host) | Elastic 2.0 (source-available) | Apache-2.0 core | Apache-2.0 |
| Self-host footprint | Postgres + ClickHouse + Redis + S3 | **1 container**, Postgres optional | Postgres + ClickHouse + RabbitMQ | 4 containers incl. ClickHouse + MinIO |
| Integration | OTel-based SDK | OTel spans (OpenInference) | OTel spans | A proxy: change the base URL |
| Built for | General LLM application observability | RAG and LLM-pipeline tracing | Long-running autonomous agents | Cost and usage analytics |

- **Langfuse.** A good fit on features. Rejected for the weight of its self-hosted stack next to
  a project that runs on one Postgres. It is the fallback if Phoenix's licence or footprint
  becomes a blocker.
- **Laminar.** Its strengths (agent transcripts, session replay) suit autonomous agents, which
  this pipeline is not, and its stack is as heavy as Langfuse's.
- **Helicone.** A proxy that logs request and response pairs, not spans, and sits in the path of
  every LLM call. It could complement tracing later for cost accounting; it does not replace it.

## Consequences

- **Licence.** Phoenix is under the Elastic License 2.0: free for internal self-hosted use, not
  to be resold as a managed service. The instrumentation libraries are Apache/MIT, so nothing
  under ELv2 enters our code. This should be stated to JRC, not discovered.
- **Exit.** The code emits OpenTelemetry, not a vendor API. Langfuse and Laminar ingest the same
  spans, so changing backend is a change of collector address, not of instrumentation.
- **Authentication.** Since version 21 Phoenix turns authentication on by default; the compose
  file disables it because the worker sends no API key. On a shared machine its ports must stay
  on an internal network or behind a proxy (`docs/security_audit.md`, finding 2).
- **Retention.** Traces grow with every run; the compose file configures no retention.
- No LangSmith anywhere in the code.
