# MCP architecture

The MCP server lets an analyst's own AI assistant work with Nómos: search the
legislation, see the parameters, get the research brief of one parameter, add a
text the library lacks, and submit what it found for review. It is an access
layer. It creates no corpus, no vector store, no ingestion code and no model
process, and it decides nothing: a text is added by a job the worker runs.

```mermaid
flowchart LR
    Host[Analyst's assistant\nClaude Code, Claude Desktop, VS Code] -->|MCP: Streamable HTTP + the analyst's login\nor stdio| MCP[Nómos MCP server]
    MCP -->|session opened as the analyst| DB[(Postgres + pgvector)]
    MCP -->|INSERT encode job, poll| JOBS[(ops.jobs)]
    WORKER[Nomergon worker\nwarm BGE-M3] -->|claim, write halfvec| JOBS
    MCP -->|params.submit_external_finding| QUEUE[(params.review_queue)]
    QUEUE --> UI[Review UI: a human accepts or rejects]
    WF[Pipeline run] --> QUEUE
```

## What it offers

| Tool | What it does | Writes |
| --- | --- | --- |
| `search_legislation` | Hybrid, full-text or vector search over citable chunks, through the database's `search_chunks()`: the same function the pipeline, the evaluation and the review UI use | an `encode` job |
| `get_legislation_chunk` | One chunk by id, to copy a quote exactly | nothing |
| `list_parameters` | A country's parameters for one system year: value held, unit, review state | nothing |
| `get_research_prompt` | The review UI's «Copy a prompt for an AI assistant» text for one parameter and year, plus how to work through this server | nothing |
| `submit_finding` | Queues a value the assistant found as a **pending proposal**, under the analyst's name | one queue item, one audit row |
| `check_source` | Says what adding a URL would do: an official act imported by its id, a document, or a refusal | a `route` job |
| `add_source` | Adds a text from its public URL: an act of an official portal as legislation, any other document as guidance | an `ingest` job, then an `embed` job |
| `ingest_status` | Where that run stands, and whether the text can be searched | an `embed` job, once |
| `connection_status` | Whose login is used, what it may do, whether a worker is alive | nothing |

The prompt `research_parameter` returns the same brief as `get_research_prompt`,
for clients that show prompts as commands.

## Whose rights a call has

The server holds no credential of its own over HTTP. Each request carries the
analyst's own PostgreSQL login (`Authorization: Basic`), and every tool call
opens its database session with it (`db.py`). So:

- what a caller may read or write is decided by PostgreSQL, from the role of
  that login (`Nomergon-worker/db/roles.sql`), not by the server;
- what the caller submits is stamped with their name by the database
  (`submitted_by`, `session_user`), not by anything the server or the model
  writes;
- a request without a login gets 401. It is never served under another name.

This is the rule of the review UI, whose one credential is the analyst's own
login (ADR 0004). Over stdio there is a single user, the person who started the
process, and the login is the one in `NOMOS_DATABASE_URL`.

A login in `nomos_reviewer` can use every tool. A search-only login
(`nomos_search`) can search and read chunks; the parameter tools answer that the
login lacks the right.

The request carries a password, so HTTP on a network needs TLS: the server's own
(`--tls-cert`, `--tls-key`) or a proxy in front. Without it the server prints a
warning when it listens on anything but localhost.

## A finding is a proposal, not a decision

`submit_finding` does not accept a value. It writes the pending item of that
parameter and system year in `params.review_queue`, marked as an external
assistant's, and a human still accepts or rejects it in the review UI. Nothing
reaches the EUROMOD export before that.

The item is built by the pipeline's own code
(`nomoscope_workflow/external.py`), so the rules of a pipeline proposal apply:

- the quote must be found in the cited corpus chunk, by the same check as a
  `supporting_extract` (`quotes.quote_span`). A quote that fails is refused,
  with the passage it resembles. A text found only on the web cannot be cited:
  it must be added first (`add_source`, below);
- a Country Report chunk (trust class `context`) is refused;
- a value EUROMOD holds from the national team is refused;
- routing (`changed`, `unchanged`, `new`) and the record the export reads are
  the diff step's.

No critic model reads the finding. The item's critique says so in its first
line, and the review UI shows «External assistant» with the name of the analyst
who submitted it.

The write is one SQL function, `params.submit_external_finding()`
(`pipeline/db/params_schema.sql`). It refuses an item that was already reviewed,
an item re-run since the server read it, an item filed under another
parameter's id, and a citation of a Country Report. It stamps `session_user` and
appends the finding to `params.external_findings`, which keeps every submission.
The reviewer role holds EXECUTE on that function and no INSERT or UPDATE on the
queue.

A pending finding is not replaced by a later pipeline run of the same
parameter-year (`queue_store.write_item`); `--force` replaces it.

## Adding a text is a job, and never grants statute-level trust

`add_source` does what the review UI's *Add sources* page does: it inserts jobs
in `ops.jobs` under the analyst's login, and the worker fetches, archives,
parses and loads (ADR 0004). The server fetches nothing itself
(`nomotheca_mcp/ingest.py`). The reviewer role could already submit these jobs,
so there is no new grant.

1. A `route` job asks the ingester what the URL is.
2. A page of a known official portal becomes an `instrument` job by national
   id: the adapter imports the act, as legislation.
3. Any other URL becomes a `document` job, and only under a kind whose trust
   class is `guidance`. A kind that would make the document `evidence` (`loi`,
   `collective_agreement` …) is refused with the kinds allowed. The pipeline's
   scout follows the same rule for what it finds on the web: an assistant that
   picked the class could add any page as a statute and then quote it.
4. When the ingest has succeeded, an `embed` job makes the text searchable.
   `ingest_status` submits it if none is waiting, so the chain survives a tool
   call that returned before the ingest ended. The server keeps no state.

The source is an http(s) URL only: a path would be a file of the worker. A
statute that no adapter reads, and a file on the analyst's computer, are added
by the analyst in the review UI.

## What stays where it was

- `Nomergon-worker` is the only process that loads BGE-M3 or holds a model
  credential. A hybrid or vector search submits an `encode` job (priority 100)
  and polls it; a liveness check on `ops.workers.heartbeat_at` turns a missing
  worker into a clear error.
- `Nomotheca-RAG/ingest` fetches, versions, translates, chunks and embeds.
- The pipeline remains the controlled update workflow; the review UI remains
  the approval boundary.
- The server exposes no arbitrary SQL. Tool inputs are bound parameters. Reads
  run in a session with `default_transaction_read_only=on` and a 30-second
  statement timeout.

## Transports

- **Streamable HTTP** (`nomos-mcp --http`): `/mcp`, stateless, JSON answers. One
  request is one database session, so the server can restart or run in several
  copies. `/healthz` answers without a login.
- **stdio** (`nomos-mcp`): for one person on their own machine.

Both use the MCP Python SDK 2.x (`MCPServer`).

## The research prompt exists twice

The brief is built in JavaScript by the review UI (`ui/src/lib/handoff.js`) and
in Python here (`handoff.py`). `tests/test_handoff.py` runs the JavaScript on
the same items and compares the two texts, so a change of wording in the UI
fails that test until it is ported.

## The one-file server in `share/`

`share/nomos_legislation_mcp.py` is a separate, search-only stdio server for
people outside the project, with its own install scripts and VS Code extension.
It still uses SDK 1.x (pinned in the file) and offers none of the parameter or
submission tools.
