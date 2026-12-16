---
title: "Nómos"
subtitle: "Design, deployment and evaluation of the system"
doc-type: "Technical report"
author: "Benoît Courty (contractor) Hannes Serruys (JRC)"
date: 2026-12-16
date-format: "D MMMM YYYY"
lang: en
format:
  typst:
    output-file: 2026-12-16-nomos_full_report.pdf
    papersize: a4
    margin: {x: 2.3cm, top: 2.3cm, bottom: 2.3cm}
    mainfont: Ubuntu
    fontsize: 10pt
    toc: true
    toc-depth: 2
    page-numbering: "1"
    shift-heading-level-by: -1
    template-partials:
      - report/typst-template.typ
      - report/typst-show.typ
---

<!-- Build: see "Full technical report" in docs/readme.md. The cover is docs/report/typst-template.typ.
     Figures: full_report_figures.py (full_*.svg) and econ_report_figures.py (econ_*.svg). -->

This **AI-generated report** is for the engineers and technical staff who will run, review or
extend Nómos. It explains how each part works, why it was built that way, what
was measured, and what is still open. A shorter report for EUROMOD users,
centred on the evaluation, is *Nómos final report* in `final_report.md`.

## Summary

- **What it does.** For one EUROMOD parameter and one system year, Nómos finds
  the value in national legislation and proposes it with the article and the
  sentence that state it. A person accepts or rejects. Nothing is written into
  EUROMOD files: accepted values leave as a change set.
- **How it is built.** One PostgreSQL database holds the law, the parameters,
  the reviews, the evaluation and the job queue. One worker holds the model
  keys, the embedding model and the internet access. Two desktop applications
  read the database and execute nothing.
- **What protects the result.** The workflow is a fixed sequence of steps, not
  a free agent. Code checks that each quote is in the cited passage, character
  for character. A proposal that fails is refused, whatever the model says.
- **Main result.** On a blind update from 2024 to 2025 over 242 parameters set
  by legislation in five countries, the reference model (GPT) has 71 % ready to
  accept, and 9 % of its proposals are wrong. Qwen3.8-27B has 68 % and 6 %;
  GLM-5.3-FlashX-Legal 72 % and 15 %; Mistral Large 4 77 % and 11 %.
- **What limits the score.** The country matters more than the model: 85 to
  91 % in Lithuania, 38 to 53 % in Ireland. Most failures are retrieval or
  corpus failures.
- **State at JRC, as reported on 8 December 2026.** The database runs on JRC's
  PostgreSQL service and the worker in a virtual machine. **Before wider use,
  several points of the security audit must be closed: TLS, default
  credentials, and the limits on what a job may fetch or call.**
- **Not measured.** Analyst time, the rate at which analysts overturn a
  proposal, and any model running on JRC's own servers.

## 1. Context

### 1.1 The task

EUROMOD is the tax-benefit microsimulation model of the European Union. Each
year, country teams read the new finance acts, decrees and codes in their own
language and type the changed figures into the parameter files: tax bands,
benefit amounts, contribution rates. EUROMOD holds about 17 000 parameters over
27 countries. No record links a parameter to the article it comes from, so the
search starts again each year.

**Not every parameter is in the law.** Some are set by the national team, some
are computed inside the model. This limits what any automation of this kind can
do, and the system has to recognise those parameters and set them aside.

### 1.2 The contract

The work was done for the Fiscal Policy Analysis Unit of the Joint Research
Centre (JRC.B.2, Seville), under an expert contract, from
July to December 2026.

| Activity | Content | Due | Chapter |
|---|------------------|-----|---|
| 1 | Parameter format: a structured description of EUROMOD parameters | 1 August | 5 |
| 2 | Legislation database: architecture, ingestion, search | 15 November | 6 |
| 3 | Agentic workflow and review application | 15 December | 7, 8 |
| 4 | Validation dataset and indicators | 15 December | 9 |
| 5 | Technical report, with a comparison of models | 31 December | 11 |

### 1.3 Pilot countries and constraints

The five pilot countries were chosen to spread two difficulties: access to the
law, and language.

| Country | Why it is in the pilot |
|-------|-----------------------------|
| France | Open data of good quality, a long list of parameters, and OpenFisca as a second source |
| Spain | A national portal with an API, plus the autonomous communities |
| Ireland | English, but acts are published as passed and rarely consolidated |
| Lithuania | A small population language, with a well-organised register |
| The Netherlands | Consolidated law in XML, with amounts indexed by notices outside the acts |

JRC set four constraints that shaped the design: no closed model in production,
several language models to compare, code to be delivered on JRC's GitLab, and
workstations without administrator rights.

## 2. Main goal

The goal is to automate part of the yearly update: for one parameter and one
system year, find the value in the law and propose it with the article that
states it. Four rules follow.

1. **A person decides.** The system proposes; an analyst accepts, corrects or
   rejects. The output is a change set per country, never an edit of EUROMOD's
   files.
2. **Every proposal carries a verbatim quote**, compared by code with the
   stored text. A proposal that cannot be traced to the law is refused by code,
   not by a model.
3. **The result is measured** on a validation dataset, with deterministic
   scoring. No language model judges another one.
4. **"Not found" is an acceptable answer.** A wrong value with a convincing
   source costs more than no value: an analyst who gets nothing looks it up, as
   today.

Two numbers summarise a run. **Ready to accept** is the share of parameters set
by legislation for which the system proposes the right value with its legal
quote. **Wrong proposals** is the share of its proposals whose value differs
from EUROMOD's.

A by-product is worth as much attention as the proposals: places where the law
and EUROMOD disagree (section 11.6).

## 3. Secondary goal: a search tool for law

The legislation database can be used without the parameter workflow, in three
ways: a chat application, the Legislation page of the review application, and
an MCP server that lets an analyst's own assistant search the corpus.

![The RAG chat. The question is asked as of a date. Each numbered statement points to a quote that was checked against the stored text ("verbatim").](screenshots/Screenshot%20From%202026-11-10%2016-15-35.png)

### 3.1 What makes it specific to law

- **Time.** A text is held by version, with its dates in force, so a question
  is answered as of a date.
- **One model of legal instruments** across countries (act, decree, statutory
  instrument, collective agreement, circular), with the links between them.
- **A trust class on each source:** evidence, guidance or context.
- **Exact citations,** in the country's own form, pointing to a passage.
- **Original language first.** The English translation stands beside the text
  and is never the text that is checked.

In the chat, the model has four tools: search the legislation, find an article
by its reference, read an article, and search the official portals. A web
result is only a lead. When an act is missing from the library, the answer
offers to ingest it.

![How the chat works: the application submits a job, the worker answers it, and the conversation is made of database rows.](full_rag_chat.svg)

### 3.2 What it is not

- **It is not a generic RAG for JRC documents.** It reads legislation and the
  few kinds of documents listed above. The parsing, the temporal model and the
  ranking would not suit reports, papers, e-mails or datasets.
- **It was not designed for many users.** It was built for a handful of analysts,
  one worker and one GPU, with three jobs at a time by default. No load test was
  made.
- **It does not hold every law.** The corpus follows the needs of the EUROMOD
  parameters. "Not found" mean "not in the library".

On 15 December 2026 the library held about 3 800 texts cut into 328 000
passages. Section 6.6 gives the detail.

## 4. Global architecture

![The whole system. The worker downloads the law, computes the embeddings, calls the language model and runs the evaluation. The database connects everything.](econ_architecture.svg)

### 4.1 One database

All parts read and write one PostgreSQL 17 database with the pgvector
extension. A central database was preferred to files for four reasons: the
corpus is costly to build and shared; a citation is a pointer (a passage and
character offsets) that must give the same text months later; the human
decisions form an audit trail; and two evaluation runs compare only if they
read the same corpus. Nothing that changes at run time is a file. What stays
in git is input: the EUROMOD exports, the curation overlays and the Country
Reports.

![The schemas of the database and who writes in each](full_database.svg)

### 4.2 Six packages, one worker, two applications

The Python code is one `uv` workspace with one lockfile. The first three
packages form a line, each using the one before it.

| Package | Codename | Role |
|--------|-----|-------------------|
| `nomotheca-ingest` | Nomotheca | Fetches, parses, stores, embeds and translates the law |
| `nomoscope-workflow` | Nomoscope | Proposes values; answers the chat |
| `nomokrisis-eval` | Nomokrisis | Runs the workflow over known cases and scores it |
| `nomergon` | Nomergon | The worker: runs the three others as jobs |
| `nomos-llm` | | Access to the language models |
| `nomos-mcp` | | MCP server for an analyst's assistant |

The two applications (review and chat) are Tauri 2 programs, Rust with a Svelte 5
interface, and share most of their front end. They hold one credential: the
analyst's own database login. There is no HTTP API between them and the worker.
An application inserts a row in a job table and reads the result.

This way, the communication with the worker is asynchronous, allowing a pool of workers if needed.

The parts exchange parameters in the format of Activity 1 (chapter 5).

### 4.3 Access to language models

A model is named by a string with a provider prefix, for example `jrc/…`,
`azure_openai/…` or `openrouter/…`. Nothing in the pipeline knows the provider.
Any OpenAI-compatible endpoint is declared in the configuration, with no code.
`mock/…` gives a deterministic model without a key, used by the tests.

Two rules protect comparisons between models:

- **No silent fallback.** If a model refuses or fails, the run says so. It never
  switches to another one.
- **The model that answered is recorded** next to the model that was asked for.
  This rule comes from an incident where a default
  deployment name overrode the requested one.

### 4.4 Observability

Every run is traced in Arize Phoenix through OpenTelemetry: one trace per run,
one span per step and per model call, with prompts, answers and token counts.
Mock runs are traced the same way. A failed run is diagnosed from its trace,
and the token figures of section 11.7 come from there.

## 5. Parameter format (Activity 1)

### 5.1 What a record holds

A record has an identity and a list of values by year. The identity is a
target, close to a URL, that names the country, policy, function and parameter:

```
euromod://FR/tinkt_fr/def_const/$tin_upthres1
```

| Block | Content | Example |
|-----|-------------|------------|
| Identity | Target, country, policy, function, name | The target above |
| Meaning | Labels and descriptions, in English and in the law's language | "Upper limit for band1" |
| Type | Scalar or schedule; unit; source type; temporal basis | `currency/year`, `income_year` |
| Usage | Where the model defines it and which functions use it | `tin_fr`, `SchedCalc`, `Band_UpLim` |
| Values | Value, validity dates, legal status, references, lineage | 11 294 for 2024 |

A proposed value adds its evidence: for each reference, the citation, the
verbatim extract, its offsets, the identifier of the passage and the trust
class; and its lineage, with the run, the model, and the prompt and agent
versions. The same envelope is used at four stages: received from EUROMOD,
completed by deterministic rules, proposed by the workflow, decided by a person.

A tax schedule is one decision for an analyst but many parameters in EUROMOD.
The export's groups put them together, so the French income-tax schedule is
proposed and reviewed as one record, `group:FR:tinkt_fr:tin_schedule`.

### 5.2 From the EUROMOD export to the store

::: {.block breakable="false"}
The database holds 3 211 parameters.

| Country | Parameters in the store |
|-------|-----------|
| Spain | 1 219 |
| France | 730 |
| Ireland | 582 |
| The Netherlands | 528 |
| Lithuania | 152 |
:::

The export is read-only and is never corrected in place. Two files per country
complete it when needed:

- **A curation overlay** (YAML), applied again after each import. It corrects
  units, and adds the temporal basis and source type that the export lacks. In
  the first exports, 146 French, 48 Irish and 54 Lithuanian parameters that hold
  a rate or a share were labelled as amounts of money. The unit matters because
  the range check and the reading of percentages depend on it.
- **An in-function file**, for parameters that EUROMOD defines inside a function
  and that the export cannot reach, such as those of the French contribution
  on high incomes (CDHR).

Corrections made by analysts in the application are rows of their own, applied
last, so they win over both. They cover metadata only, never identity or values.

### 5.3 Temporal bases

"The value for system year 2025" does not name a date. EUROMOD follows three
conventions, and the format makes them explicit.

![The three temporal bases and the date each one reads](full_temporal.svg)

The income-year basis applies to 32 French parameters. EUROMOD's system year
2025 holds the schedule enacted by the finance act for 2025, and applies it to
2025 incomes. French law labels the same schedule by the income it is assessed
on, 2024. The basis is therefore a rule for finding the text, not a statement
about which incomes EUROMOD taxes. The one-year shift is defined in one
function and nowhere else.

The dates of the 2025 schedule are not the normal French procedure. Normally,
the finance bill for year N+1 is voted before the end of year N and applies to
the incomes of year N, although the act bears the name of year N+1. Because of
government instability, the finance act for 2025 was not adopted in
December 2024 but in February 2025, and article 197 in its new version is in
force only from 16 February 2025. It still applies to 2024 incomes: the delay
changes the date of the text, not the one-year shift.

For the first band limit, EUROMOD holds 11 294 for 2024 and 11 496 for 2025.
The text that applies to 2025 states 11 497. This is a one-unit
difference of the kind counted in section 11.6.

### 5.4 The change set

The export back to EUROMOD is a change set per country (ADR 0005). It contains
the net metadata edits and the values a person accepted as changed or new, or
corrected. A value confirmed as unchanged is not exported. The application and
the command line read the same database view, so they cannot differ.

### 5.5 Questions still open

The questions raised during the work were sent to the EUROMOD team in
`questions.md`. Two have an answer in the repository: the deployment, and the
Irish groups. The hypotheses on conventions, including the temporal bases
above, and the questions on individual parameters in France, Ireland, Spain and
Lithuania **have no recorded answer**. The bases were tested on EUROMOD's own
history, but the EUROMOD team has not confirmed them.

## 6. Legislation database and ingestion (Activity 2)

### 6.1 The stages

![The stages of ingestion, and the structure that is loaded](full_ingestion.svg)

Ingestion follows a list of wanted texts, not a crawl. A text enters because a
parameter needs it, because an analyst adds it, or because a run found it
missing.

- **Archive first.** The raw file is stored with its address, date and SHA-256
  before anything reads it. After a parser is improved, `reparse` reads the
  archive again, without the network.
- **Parsing is a pure function** from bytes to a neutral structure, so it is
  tested on saved files.
- **One module writes to the legislation tables.** Each version is loaded in
  one transaction, and loading the same text twice changes nothing.
- **Embedding and translation are later jobs** that process whatever passages
  lack a vector or a translation. They can be stopped and resumed.

A passage is at most 6 000 characters, cut at a line break when there is one.
It keeps its offsets in the article and a header that names the act and the
article.

### 6.2 The temporal model

An article (unit) keeps its identity for good. Its successive wordings are
versions with a validity range. PostgreSQL itself refuses two versions of one
article that cover the same day, through an exclusion constraint on the range.
"The law as of 1 July 2025" is then one condition:

```sql
WHERE v.validity @> DATE '2025-07-01'
```

This is only as good as the dates the portals give. Two corrections show it.
In Spain, 2 245 versions had to be closed because the portal's repeal date was
not read. In Ireland, acts are held as passed, so a section can look in force
although a later act replaced its figure.

Relations between instruments are stored too: amends, repeals, inserts,
renumbers, corrects, codifies, implements and cites. The search follows
"implements" from a provision to the instruments made under it. Only the Irish
adapter records these links today, 1 135 of them.

### 6.3 Trust classes

| Class | Texts | Content | Use |
|---|--|----------|-----------|
| Evidence | 3 501 | Acts, decrees, orders, collective agreements | Can support a value |
| Guidance | 323 | Circulars, administrative doctrine | Can support a value; the proposal is marked as guidance |
| Context | 5 | EUROMOD Country Reports | Never quoted: they describe the model, so the proof would be circular |

The search excludes by class, not by type of document. For a document added by
an analyst, the class follows from the kind the analyst states, and an
unnamed kind is guidance. A document found on the web can never become
evidence. Collective agreements are evidence, because in France they set some
contribution rates (ADR 0006).

![Adding a document. The trust class follows from the answer to "What is it?" and is shown before the document is added.](screenshots/Screenshot%20From%202026-11-10%2019-01-58.png)

### 6.4 Countries

The shared part of the ingester is about 6 600 lines of Python. The adapter of
one country is 650 to 2 300 lines, so a country uses about 80 % shared code.

| Country | Sources | Lines | Main difficulty |
|-----|---------|---|---------------|
| FR | DILA open data (codes, acts, official journal), collective agreements (KALI) | 1 020 | KALI exists only as bulk files; application dates are in notes |
| ES | BOE consolidated law API, official journal, regional gazettes | 1 283 | The communities' yearly budget acts are not consolidated |
| IE | eISB, Law Reform Commission, statutory instruments | 2 029 | Acts and instruments are published as made |
| LT | TAR register | 647 | PostgreSQL has no built-in Lithuanian stemmer |
| NL | BWB consolidated law, Staatscourant | 1 140 | Indexed amounts are in editors' notes or ministerial notices |
| EE | National register | 1 691 | Corpus only |
| FI | National portal | 2 283 | Corpus only |
| IT | National portal | 1 684 | Corpus only |

Estonia, Finland and Italy were added on 27 November, after the five pilots. Each
came as an adapter, plus its rows for languages, jurisdiction and source in one
migration. They have no EUROMOD parameters in the store, so nothing can be said
about their results. **Hours were not recorded**, so this report
gives no cost per country. The short report ranks the kinds of work in its
section 7.1.

Annex C gives the notes for each country.

### 6.5 Search

![How passages are found. The lower part is what makes the search specific to law.](full_retrieval.svg)

The basic search is one SQL function, `search_chunks()`, used by the workflow,
the evaluation, the applications and the MCP server. It filters first, then
ranks by words and by meaning, and fuses the two lists by rank.

The other passages are added by rules, each taken from a failure seen in a run.
For example, an Irish act that amends by substitution ("the substitution of
€191.10 for €181.70") shares no word with the description of the parameter. It
does contain the figure EUROMOD holds, so the search looks for that figure. The
held value is an input of the run, so this gives nothing away.

A first proposal reads about 25 extracts, some 80 000 characters of law.

**Weight of the search by words.** PostgreSQL's ranking does not know that a
word is rare, so common fiscal words favour long amending acts. Halving the
weight of that list put the right article among the first 15 in 70 % of 92
cases, against 59 % before.

**Choice of the embedding model.** Five models that run on the project's GPU
were compared on 64 questions, all countries together.

| Model | In the first 3 | In the first 15 | Mean reciprocal rank |
|--------|---|---|---|
| **BGE-M3** (used) | **59 %** | **89 %** | **0.49** |
| gte | 55 % | 89 % | 0.46 |
| Qwen3-Embedding 0.6B | 56 % | 78 % | 0.44 |
| E5 | 45 % | 83 % | 0.39 |
| Arctic | 44 % | 72 % | 0.42 |

These are the figures of the search by meaning alone. A later test on 92 cases
gave Qwen3 a small lead over the five countries (71 % against 68 % in the first
15) but a weaker result in Lithuanian (2 of 7 against 5 of 7). BGE-M3 was kept.
Two rerankers were also tried. Both lowered the share of right articles in the
first 15, from 84 % to 83 % and 66 %, and added 5 and 8 seconds per question.

**Languages.** The search runs in the language of the law. The description of
a parameter is translated into that language for the query. Legal texts are
translated into English for the reviewer only.

### 6.6 The corpus

| Country | Texts, 15 December 2026 |
|-------|-------------|
| France | 1 468 |
| Spain | 1 288, of which 539 from the autonomous communities |
| Ireland | 422 |
| The Netherlands | 377 |
| Lithuania | 273 |

The total is about 3 800 texts and 328 000 passages. On 8 December, with a
corpus of nearly the same size, the core database took 6.5 GB, about 20 KB per
passage with its vector and indexes. Phoenix took another 4.9 GB.

## 7. Agentic workflow and review application (Activity 3)

### 7.1 A fixed sequence

![The steps of one run, its two loops and its checks](full_workflow.svg)

The workflow is ordinary Python: each step is a function that takes the state
and returns what it changes. Only `propose`, `critique` and the scout call a
model, through PydanticAI, which makes the model fill a typed structure.

1. **frame** builds the query from the parameter's label and description, in the
   law's language.
2. **retrieve** collects the passages (section 6.5).
3. **propose** returns a value, its start date, the passage cited and the exact
   quote; or a computation over quoted figures; or "not found", naming the
   source it lacks.
4. **critique** runs the checks by code. If they pass, a second model call asks
   three questions: does the quote support this value for this parameter, are
   the dates consistent, is the value plausible?
5. **diff** compares with the value EUROMOD holds and gives the routing.
6. **enqueue** writes the item for review.

A refused proposal goes back with the reason. There are two attempts, and a
third in three cases where the last refusal gives the model something new to
work on: a misquote, a later amendment, or a refusal the critic never saw.

### 7.2 Routing

| Routing | Meaning | Can be accepted |
|------|---------------|---|
| `changed` | The law states another value than EUROMOD | Yes |
| `unchanged` | The law confirms the value | Yes |
| `new` | EUROMOD holds no value for that year | Yes |
| `provisional` | The text found is probably last year's | No |
| `not_found` | No value, with the source that is missing | No |
| `national_team_source` | Set by the national team; no model is called | No |
| `derived` | Computed from another parameter; no model is called | No |

A refused proposal keeps its routing and carries the verdict of the critique,
so the analyst sees what was refused and why.

### 7.3 The checks made by code

**The quote.** It must be in the cited passage, character for character. Only
differences of whitespace and typography are ignored. If the model cites the
wrong passage but exactly one retrieved passage contains the quote, the
citation is corrected. If two do, the proposal fails.

**A computed value.** Some values are in no text, such as a monthly amount set
as a share of another. The model may give a formula. Each figure in it needs
its own quote, checked the same way, and the quote must state that figure. Only
the four operations, rounding and a closed list of constants (12 months,
52 weeks and similar) are allowed. The formula is recomputed by code, and the
result of the computation is what is proposed, not the figure the model typed.

**The dates and the range.** The start date must fit the system year and the
temporal basis. A rate must lie between −1 and 1, unless its unit says
otherwise. The bands of a schedule must be in order.

For a value stated directly, code proves that the quote exists in the law. It
does not prove that the quote is about this parameter. That judgement belongs
to the critic model, then to the analyst, and it is where the remaining errors
come from (section 11.5).

### 7.4 Filling the gaps

When the answer is "not found", the model names what it lacks. Two steps
follow, at most twice:

- **scout** searches the country's official portals, reads the identifiers of
  acts from the addresses found, and ingests at most two acts. For listed
  administrations (in France: Cnav, Unédic, BOFiP) it can fetch a circular,
  always as guidance. Text read on the web is never quoted.
- **locate** looks for the named act or article in the library. It matters as
  much as the scout: the needed article is often held, but ranked too low.

::: {.block breakable="false"}
A review of 397 "not found" answers on 26 November shows why.

| Situation | Cases |
|-----------------------|--|
| Every act the system asked for was already held | 215 |
| Not set by legislation | 64 |
| An act was missing | 56 |
| The answer names no act | 35 |
| The act had been ingested since | 20 |
| The act was held, the needed version was not | 7 |
:::

### 7.5 Rules learned from the runs

- **An old amending act is not the law in force.** It remains "in force" as an
  act for ever, while the article it changed is amended again. The proposal must
  quote the consolidated article. When none exists, as often in Ireland, later
  amendments are put in view before the critic decides. This rule still depends
  on the critic model.
- **The amount in force, not an average.** EUROMOD labels many amounts "full-year
  average" but often holds the amount of April. The system proposes the amount
  in force.
- **A system year is the whole year.** Some 2025 values were published after
  1 July, so versions that start later in the year are added and marked.
- **Confirming a value is not blocked by its date.** The start date of an
  unchanged value changes nothing in the export.

### 7.6 The review application

![Review of one proposal. The sentence of the act is shown with its source, beside the value EUROMOD holds.](screenshots/Screenshot%20From%202026-11-10%2018-57-00.png)

The everyday pages are the overview, the review queue, the parameters, the
legislation, the sources to add and the history. Pages for specialists (golden
set, evaluation, environmental impact, jobs) appear behind a switch.

A decision is one call to a database function, which writes the audit line and
updates the item in the same transaction. The author is the database login of
the session, not a name sent by the application. The audit table is
append-only. A new run never replaces an item already decided, unless it is
forced.

![Correcting a parameter's metadata. The identity and the values cannot be edited here.](screenshots/Screenshot%20From%202026-11-10%2018-58-01.png)

![The history of decisions](screenshots/Screenshot%20From%202026-11-10%2019-02-24.png)

### 7.7 The MCP server

An analyst can connect their own assistant to the corpus. It can search, list
parameters, get a ready-made research prompt, ask for a source to be added, and
submit a finding. A finding goes through the same quote check and becomes a
pending proposal, never a decision. A source added this way can be an official
act or guidance; the assistant cannot grant evidence status to any other
document. Over HTTP, the server holds no credential: each request carries the
analyst's own database login.

## 8. The worker

![The states of a job, and the lanes on which jobs run](full_job.svg)

### 8.1 Why one worker

Model keys, the GPU and internet access are in one place. The workstations need
no Python, model or key, and only one machine needs a way out to the internet.
The job table is in PostgreSQL, so no message broker was added (ADR 0004).

### 8.2 How it runs

The worker claims queued rows with `FOR UPDATE SKIP LOCKED`, so several workers
could share the queue. Each job is a subprocess of one of the command-line tools,
with a payload validated against a typed model. Its output lines become events
that the application displays as they come.

| Job type | Work | Needs |
|-----|---------------|-----|
| `workflow` | Proposals for parameters | LLM, embeddings |
| `ingest` | Fetch and load a text | Internet |
| `embed` | Vectors for the passages that lack one | GPU |
| `translate`, `translate-params` | Translation of laws, of parameter texts | LLM |
| `encode` | Vector of one search query | Embeddings |
| `chat` | One answer in the chat | LLM, embeddings |
| `eval`, `draft-golden` | Evaluation runs, draft cases | LLM, embeddings |
| `impact` | Energy and carbon estimate from the traces | |

Two choices have consequences for operations. A job whose worker died is marked
failed and **is not queued again**: a person submits it again, and embedding and
translation then resume where they stopped. And there is **no scheduler**: the batches of translation and embedding are
started by hand.

### 8.3 Configuration

The worker reads the `.env` file again for each job, so a new key or model needs
no restart. It publishes the models it may use, and the applications offer only
those. An analyst can change the default models and an endpoint's address from
the application; the database keeps who changed what. A key can never be set or
read that way, and the address of an endpoint that has a key cannot be changed,
so that a login cannot redirect a key.

### 8.4 Three variants of one image

| Machine | Command |
|---------------|------|
| NVIDIA GPU with its container toolkit | `make up-gpu` |
| NVIDIA GPU, no administrator rights | `make up-gpu-direct` |
| No GPU | `make up-cpu` |

On the development machine (GTX 1080 Ti), BGE-M3 takes about 4.3 GB of GPU
memory and embeds 7.5 articles per second. A CPU is about twenty times slower.

## 9. Evaluation pipeline (Activity 4)

### 9.1 The blind test

![The blind test](econ_blind_test.svg)

The value of the target year is removed from the record before the run. The
workflow receives what EUROMOD held up to 2024, searches the law of 2025 and
proposes a value. Scoring happens afterwards. The evaluation calls the same
workflow code as production, and never writes to the review queue.

*One leak was found:* Some Irish descriptions in the EUROMOD export mention later
years' values. It is listed in section 12 and not corrected in the results.

### 9.2 Three datasets

| Dataset | Content | Purpose |
|------|-------------|------------|
| Golden set | 113 parameters (FR 59, ES 17, NL 15, IE 11, LT 11), expected value and citation, verified by a person | Regression test on known hard cases |
| Country benchmark | Every parameter with a 2025 value: FR 345, NL 126, LT 117 | Full picture of one country |
| **Panel** | **250 parameters, 50 per country** | **Comparing models** |

The panel keeps each country's own mix of changed and unchanged values.

| Country | Changed or new | Unchanged | Not set by legislation |
|---|---|---|---|
| The Netherlands | 40 | 10 | 0 |
| France | 27 | 22 | 1 |
| Ireland | 11 | 36 | 3 |
| Spain | 9 | 40 | 1 |
| Lithuania | 7 | 40 | 3 |
| **Total** | **94** | **148** | **8** |

The 8 parameters not set by legislation are outside the rates, which leaves 242.

### 9.3 Scoring

Scoring is deterministic. Values are brought to a common form first: percentages,
periods, EUROMOD's own formulas, and schedules compared band by band. Two
numbers are then equal or not, with a tolerance of one part in a billion for
rounding in the computer.

![How one run is counted](econ_outcomes.svg)

| Indicator | Question it answers |
|-------|------------------|
| **Ready to accept** | How much of the update can be prepared? |
| **Wrong proposals** | When it proposes, how often is it wrong? |
| Coverage | For how many parameters does it propose something? |
| Change recall | Of the values that changed, how many are found? |
| Verbatim extract | Is the quote in the cited text? |
| Citation | Is it the expected article? (golden set) |
| Retrieval recall | Did the expected article reach the model? (golden set) |

When the quoted law and EUROMOD differ by exactly one unit of the last digit,
the case counts as ready and is stored as a finding.

Each run records its models, prompt and agent versions, settings, dataset hash
and scoring version. An interrupted run can be resumed with its original
settings, an old run can be scored again without a model call, and two runs can
be compared case by case.

### 9.4 OpenFisca as a second source

OpenFisca holds 2 836 French parameters with their own references. It was
imported at a fixed commit to draft golden cases and suggest links. It
corroborates and never serves as evidence: no proposal can quote it.

### 9.5 Limits of the method

- **One run per model** in most cases. Two runs of the same code differ by one
  or two parameters per country.
- **The reference is EUROMOD**, which can be wrong. The rate of wrong proposals
  is an upper bound on real errors.
- **The value and the quote are certified, not the start date.**
- **No human measurement.** The contract outline asks for review metrics. The
  system records the decisions needed to compute them, but no analyst trial took
  place, so there is no review time and no overturn rate.
- **Retrieval strategies were compared only in part**, on whether the right
  article is found (section 6.5), not on final proposals.

## 10. Deployment at JRC

### 10.1 What runs where

![The deployment at JRC as reported on 8 December 2026](full_deployment.svg)

The contractor has no access to the JRC network. This section describes what
JRC reported on 8 December 2026 and what the code supports. Where the two
applications run in practice, and the state on the date of this report, are to
be confirmed by JRC.

### 10.2 Minimum and sizing

| Part | Recommended |
|------|----------------|
| Database | PostgreSQL 16 or 17 with pgvector 0.7 or later; 4 vCPU, 16 GB of memory, 100 GB of SSD |
| Worker | One Linux VM, 16 GB of memory, one NVIDIA GPU with 8 to 16 GB (a CPU works, slowly) |
| Workstation | The application and a route to the database |
| Language model | One endpoint with structured output and a long context |

A corpus for 27 countries at the pilot's density would take a few tens of GB.
The 100 GB leave room for maintenance and index builds.

### 10.3 Database roles

| Role | Rights |
|-----|------------------|
| Owner | Creates and upgrades the schemas |
| `nomos_worker` | Reads and writes data, cannot change the schema |
| `nomos_reviewer` | Reads everything; writes only a decision, a metadata edit, a finding, a job, a golden verdict or the model settings |
| One login per analyst | Member of `nomos_reviewer`, so each decision has an author |
| `nomos_search` | Searches the corpus only, for colleagues outside the project |

The database follows the code through numbered migrations and schema files that
can be applied twice without harm. `make upgrade` applies what is missing;
nobody runs SQL by hand. The review application compares the database with the
version it was built for and names what is missing.

### 10.4 Lessons from the installation

| Obstacle | Answer |
|----------|--------------|
| No administrator rights on the VDI | The applications are built and run in a Podman container (`make ui`) |
| No NVIDIA container toolkit | A variant of the worker that mounts the GPU devices directly |
| pgvector must be created by a DBA | One statement to request, documented; all other extensions are trusted |
| No TLS on the database server | **Open**: the applications do not support TLS yet either |
| Web search blocked or throttled from the JRC network | SearXNG hosted with the worker, through the one search engine that answers |
| The list of models changes | Models are configuration; no code depends on one |

### 10.5 Security audit

An internal audit on 15 November listed 13 findings. Their state on 8 December:

| State | Findings |
|----|--------------------|
| Fixed | Unvalidated ingest payloads; content security policy of the applications |
| Mostly or partly fixed | The decision function stored the reviewer's item without checking it (partly); a group of smaller points (mostly) |
| **Open** | Default credentials and published ports in the development stack; no TLS to the database; the worker can be asked to fetch internal addresses (SSRF); a job can name a model outside the published list; known advisories in dependencies (42 Python, 9 JavaScript); container running as root; image versions not pinned; file paths in the collective-agreement archive; any analyst can read every job's payload and log, chats included |

The audit found no credential in git, no SQL injection and no key on the
workstation. At least the credentials, TLS, SSRF and the model list should be
closed before the system is opened to more than the project team. The details
are in `security_audit.md`.

### 10.6 Code audit

A code audit on the same date found 18 defects. All are fixed, each with a
test.

### 10.7 Other open points

To settle with JRC: one login per analyst, the backup policy, where Phoenix runs
and how long traces are kept, and who updates the corpus.

## 11. Evaluation results

### 11.1 The question and the models

JRC cannot use OpenAI models in production. Can an open-weight model replace the
GPT reference?

| Name here | Proposes | Checks | Served by |
|-------|------|------|-----|
| GPT | gpt-6.1-terra | gpt-6.1-sol | Azure |
| Qwen | Qwen3.8-27B | itself | OpenRouter |
| GLM Legal | GLM-5.3-FlashX-Legal | itself | OpenRouter |
| Mistral | Mistral Large 4 | itself | Azure |

The open models check their own proposals, as they would on a server that hosts
one model. All four runs use the panel, prompt 0.20.0 and agent 0.10.4. They date
from 8 December, and 15 December for Mistral.

Two warnings on names. GPT@JRC serves **GLM-5.3-Flash**, which is another model than
GLM-5.3-FlashX-Legal and has no panel result. It serves Qwen3.8-27B in an
8-bit version (FP8), which was not tested as such.

### 11.2 Panel results

| 242 parameters | Ready to accept | Wrong proposals | Not found | Refused | Error |
|----|---|---|--|--|--|
| Mistral | **77.3 %** (187) | 11.4 % (24 of 211) | 28 | 3 | 0 |
| GLM Legal | 71.9 % (174) | 14.7 % (30 of 204) | 32 | 4 | 2 |
| GPT | 71.1 % (172) | 9.0 % (17 of 189) | 47 | 6 | 0 |
| Qwen | 68.2 % (165) | **6.2 %** (11 of 176) | 47 | 17 | 2 |

::: {.block breakable="false"}
Case by case, the models do not succeed on the same parameters:

| Comparison | Only the first is ready | Only the second is ready |
|-----|---|---|
| Mistral and GPT | 22 | 7 |
| Mistral and GLM Legal | 20 | 7 |
| Mistral and Qwen | 27 | 5 |
| GPT and Qwen | 23 | 16 |
| GPT and GLM Legal | 14 | 16 |
:::

- **Mistral leads**, by finding more. Its wrong proposals are more numerous than
  GPT's.
- **GPT, GLM Legal and Qwen cannot be ranked on "ready to accept"**: nine
  parameters separate them.
- **They differ on errors.** GLM Legal gives a wrong value where the others
  abstain. Qwen abstains most and errs least.

![Ready to accept, wrong proposals and left to the analyst](econ_results_panel.svg)

Mistral Large 4 weighs about 1 061 GB, against 31 GB for Qwen3.8-27B-FP8 and
328 GB for GLM-5.3-Flash. It is not a candidate for JRC's servers today. Smaller
Mistral models of 121 and 134 GB are the next ones to test.

### 11.3 By country

| Ready to accept | GPT | Qwen | GLM Legal | Mistral |
|---|---|---|---|---|
| Lithuania (47) | 85 % | 87 % | 85 % | 91 % |
| France (49) | 88 % | 76 % | 88 % | 88 % |
| Spain (49) | 76 % | 61 % | 69 % | 80 % |
| The Netherlands (50) | 68 % | 66 % | 66 % | 74 % |
| Ireland (47) | 38 % | 51 % | 51 % | 53 % |
| Four countries without Ireland | 79 % | 72 % | 77 % | 83 % |

The spread between countries is 36 to 50 points for one model. Between models,
it is 6 to 18 points in one country. The cause is how each country publishes
its law. Lithuania and France consolidate. The Netherlands indexes amounts in
notices, and some parameters combine several acts. Ireland publishes acts as
passed, so nothing says that a figure still holds, and the system then declines
to propose it.

**Values that changed are harder.** Of the 94 changed or new values, Mistral
finds 69, GPT 66, GLM Legal 64 and Qwen 56.

### 11.4 The effect of the library and the code

![Results with one pair of models, before and after the corpus and pipeline work of November](full_progress.svg)

In November, work went into the corpus, the parsers, the search and the prompts,
with the language models unchanged. Over all 340 French parameters set by
legislation, the share ready to accept rose from 69.1 % to 82.9 %. It rose in
Ireland, Spain and the Netherlands too. The French panel fell by four parameters
in the run shown, and two of the five it had lost came from corpus errors. They
were fixed the same day, and the full French run that followed has 42 of the
49 panel parameters ready.

**Earlier comparison of open models.** On 19 November, on four countries (192
parameters), GPT reached 65.6 %, DeepSeek V4 Flash 65.1 % and MiniMax M2.7
66.1 %, with 11, 11 and 12 wrong proposals. These used an older prompt and older
GPT models, so they cannot be read against the December figures. MiniMax is
being withdrawn from GPT@JRC.

**Models that did not work.** Mistral Small 3.2 (7.7 % correct on Lithuania) and
Gemma 4 31B (1 of 40 French cases) do not fill the answer structure reliably on
long legal texts. GLM-5.3-Flash reached 60 % on 40 French cases, with GPT as
critic.

### 11.5 What the errors are

**No run produced an accepted proposal with an invented quote**: the check makes
it impossible. The wrong proposals are real sentences from the wrong place:

- the figure of an old amending act, since replaced;
- the right article, the wrong row of its table;
- a revaluation later in the year, when EUROMOD holds the earlier amount;
- the general rule, proposed for a special group.

Nine parameters are wrong with all four models. On eight of them, the three
models run on 8 December give the same answer, which points to the text, the
description of the parameter or EUROMOD's value rather than to the model.

### 11.6 Values to check in EUROMOD

::: {.block breakable="false"}
**None of these has been checked by a person.**

| Country | Parameter or group | EUROMOD | Law |
|---|---------|----|----|
| France | 17 values | | One unit away |
| Ireland | `$bunct_Rate3` | 191.9 | 191.10 |
| Ireland | `$tscer_prsiB_rate` | 2.01 % | 2.11 % |
| Ireland | `$txcin_upthres2` | 27 383 | 27 382 |
| The Netherlands | Maximum premium wage | 75 860 | 75 864 |
| The Netherlands | Average health premium | 1 905 | 1 880 |
| The Netherlands | Four social-assistance amounts | Typed with a space, "1345. 45" | |
| Spain | Minimum living income (IMV) | 7 905.80 | 7 905.72 |
:::

### 11.7 Time, tokens and cost

| Panel of 250 | GPT | Qwen | GLM Legal | Mistral |
|---|---|---|---|---|
| Time per parameter | 55 s | 142 s | 292 s | 230 s |
| Whole run | 59 min | 2 h 32 | 5 h 13 | 4 h 09 |
| Prompt tokens | 16.0 M | 18.3 M | 16.3 M | 15.4 M |
| Completion tokens | 0.26 M | 7.2 M | 8.5 M | 5.5 M |
| Cost | not measured | about $15 | about $17 | about $22, list price |

Times are those of commercial services. Speed on JRC's servers is unknown.

![Where the prompt tokens went](full_tokens.svg)

On a self-hosted model, tokens are throughput. After a "not found", 72 % of the
proposals made with more text end "not found" again. Two savings were made:

- **Reading answers leniently.** MiniMax wrote `"null"` as text where no value
  was expected, and each such answer caused a second full call. Reading it for
  what it says would have avoided 30 % of MiniMax's recorded proposal tokens.
  It has not been confirmed on live MiniMax runs.
- **Not calling the critic after a refusal by code** saves about 2 % of prompt
  tokens, with 143 right values against 144 on 190 cases.

Shortening what a retry reads was tested and rejected: a third of the retries
that succeed cite a passage already read.

**Energy.** The impact page estimates consumption from the traces with
EcoLogits. On 16 December, 48 652 LLM calls gave less than 6 kWh and 2 kg of
CO₂ equivalent, based on the average EU electricity grid.
This covers the calls with a model known to EcoLogits, and
not the embeddings or the development machine.

![The impact page on 16 December 2026](screenshots/2026-12-16-impact.png)

### 11.8 Limits of these results

- One run per model; 50 parameters per country, so one parameter is 2 points.
- GPT is checked by a stronger model, the others by themselves. The comparison
  is between realistic set-ups, not between models in identical conditions.
- No model was run on GPT@JRC.
- One update only, 2024 to 2025.
- Each parameter counts the same, whatever its weight in the simulated budget.

## 12. Perspectives

The roadmap (`roadmap.md`) holds the state and measurements of each item.

### 12.1 Accuracy and search

- **Refuse an old amending act by code.** Today the critic model decides, and
  the open models apply the rule less strictly.
- **Links from an act to the instruments made under it**, for countries other
  than Ireland.
- **Real dates for the sections of the main Irish acts**, held as passed.
- **Values assembled from several acts**, such as the Dutch tax credits.
- **Weight rare words** in the search, and rank down texts that have run out.
  About 30 % of the text "in force" on 1 July 2025 looks expired and takes 12 % of
  what the model reads, yet only 1 of 189 citations was such a text. This costs
  search slots more than correctness.
- **Reuse the articles already found.** 720 parameters have a checked citation
  that could be the first place to look the following year.
- **Use each portal's own search** in place of a general web search.

### 12.2 Cost

Propose the parameters of one article in one request; get fewer refusals on the
first attempt; give a first proposal fewer passages and widen only on failure.
The last is built and switched off: with 8 passages it used 4 % more tokens.

### 12.3 Evaluation

1. Run the panel with **GLM-5.3-Flash and Qwen3.8-27B-FP8 on GPT@JRC**. These are
   the models JRC can use, and the figures here do not cover them.
2. Repeat runs of one model, to measure the noise.
3. Keep later years' values out of the parameter descriptions.
4. Time two or three analysts with and without the system.

### 12.4 Countries and other models

Estonia, Finland and Italy need their EUROMOD exports and a national expert.
Czechia and Austria have the best sources among the others; access to the
Slovenian register was requested. Hours should be recorded this time. The JRC
models EDGE-M3 and DIRECT remain to be assessed.

### 12.5 Operations, and a wider use

A scheduler, the open points of section 10.5, and a named person for the corpus
are the conditions for regular use. Opening the search tool to many users would
require a load test, more than one worker and a web front end. Opening it to
other kinds of documents would require another parsing, another temporal model
and another ranking. It would be a new project that could reuse the job table,
the model access and the quote check.

## 13. Conclusions

**What was delivered.** A parameter format, with 3 211 parameters loaded for
five countries. A legislation database with eight country adapters and a search
made for law. A workflow that proposes values with checked quotes, and an
application to review them. An evaluation pipeline with three datasets. A
comparison of four models under the same conditions of code and corpus.

**The answer to the main question.** Part of the update can be prepared by
machine. The reference model has 71 % of the parameters set by legislation ready
to accept, and 9 % of its proposals are wrong. Qwen3.8-27B, an open model of the
size JRC already serves, has 68 % and 6 %.

**What the pilot showed.**

1. The quote check removes invented sources. It does not remove a true quote
   about the wrong thing, so a person must read each proposal.
2. The corpus and the search limit the score more than the model does.
3. Open models are close to GPT on this task, and one exceeds it.
4. Some parameters are in no act. No model will change that.

**What it is not.** It is not an automatic update, a general document search or a
complete law database.

**What JRC has to decide next.**

| Decision | What is known | What is missing |
|-----|---------|---------|
| Production model | Qwen3.8-27B makes the fewest errors | A panel run on GPT@JRC |
| Hosting | The parts run at JRC | Closing the security points |
| Countries | Estonia, Finland and Italy are readable | Exports, experts, an effort figure |
| Upkeep | Updates are started by hand | A person in charge of the corpus |

```{=typst}
#pagebreak()
```

## Annex A. Parameter schema

Main fields of a record. The full schema is in `Param_Schema/`.

| Field | Content |
|--------|------------------|
| `country`, `model_target`, `model_address` | Identity in EUROMOD |
| `value_type` | `scalar` or a schedule |
| `unit` | For example `currency/year`, `currency/hour`, `/1` (a rate), `/100` (percentage points), `ratio` (a multiplier) |
| `label`, `description`, `explanation` | Texts by language |
| `temporal_basis` | `in_force`, `income_year`, `start_of_year` |
| `classification`, `usage` | Category, and where the model uses the parameter |
| `values[].value`, `valid_from`, `valid_to` | The value and its validity |
| `values[].legal_status`, `source_type`, `official_journal_date` | Its legal origin |
| `values[].references[]` | `title`, `supporting_extract`, `extract_offsets`, `jrc_database_id`, `source_trust_class` |
| `values[].lineage` | `proposed_by`, `run_id`, `model`, `prompt_version`, `agent_version`, `confidence`, `retrieval_trace` |

## Annex B. Runs and detailed counts

| Run | Model | Identifier |
|-|---|----------------|
| 301 | Qwen | `eval-20261208T104113Z-qwen-qwen3-8-27b-fc9e0a` |
| 302 | GLM Legal | `eval-20261208T131421Z-z-ai-glm-5-3-flashx-legal-83d878` |
| 304 | GPT | `eval-20261208T193514Z-gpt-6-1-terra-b9c76e` |
| 306 | Mistral | `eval-20261215T100736Z-mistral-large-4-latest-abfaca` |

Each cell gives ready / wrong / not found / refused / error.

| Country | GPT | Qwen | GLM Legal | Mistral |
|---|----|----|----|----|
| Lithuania (47) | 40 / 1 / 4 / 2 / 0 | 41 / 0 / 4 / 2 / 0 | 40 / 1 / 6 / 0 / 0 | 43 / 1 / 3 / 0 / 0 |
| France (49) | 43 / 3 / 3 / 0 / 0 | 37 / 3 / 6 / 3 / 0 | 43 / 4 / 0 / 1 / 1 | 43 / 5 / 1 / 0 / 0 |
| Spain (49) | 37 / 2 / 9 / 1 / 0 | 30 / 1 / 14 / 4 / 0 | 34 / 6 / 7 / 2 / 0 | 39 / 4 / 5 / 1 / 0 |
| Ireland (47) | 18 / 6 / 20 / 3 / 0 | 24 / 4 / 11 / 6 / 2 | 24 / 9 / 12 / 1 / 1 | 25 / 8 / 13 / 1 / 0 |
| Netherlands (50) | 34 / 5 / 11 / 0 / 0 | 33 / 3 / 12 / 2 / 0 | 33 / 10 / 7 / 0 / 0 | 37 / 6 / 6 / 1 / 0 |
| **Total (242)** | **172 / 17 / 47 / 6 / 0** | **165 / 11 / 47 / 17 / 2** | **174 / 30 / 32 / 4 / 2** | **187 / 24 / 28 / 3 / 0** |

::: {.block breakable="false"}
November runs used in section 11.4:

| Scope | Date | Ready to accept | Wrong proposals |
|-------|---|----|----|
| France, all parameters | 16 Nov | 235 of 340 | 13 of 248 |
| France, all parameters (run 262) | 24 Nov | 282 of 340 | 14 of 296 |
| Netherlands, panel (runs 247, 253, 260) | 24 Nov | 27, 32, 33 of 50 | 5 of 32, 3 of 35, 3 of 36 |
| Four other countries, panel (run 261) | 24 Nov | 129 of 192 | 11 |
:::

All other runs are in `jrc_models_benchmark.md`.

## Annex C. Notes by country

**France.** One identifier per article version. The parser loads the versions in
force since 2023. Some articles state in a note the date from which they apply.
Cross-references between the legislative and regulatory parts of a code are
followed, because the first often says "fixed by decree". Collective agreements
need a local copy of the KALI files, about 1.8 GB.

**Spain.** The consolidated API also serves regional tax laws under the
identifiers of regional gazettes. Regional acts are filed under their community,
and a regional parameter is searched in national law and its own community only.
A citation names the community, since two can have an act with the same number.

**Ireland.** Three sources complement each other: acts as passed (eISB), revised
acts for some laws (Law Reform Commission, current state only), and statutory
instruments as made. The Taxes Consolidation Act 1997 has no revised version. The
official directory of changes gives amendment links.

**Lithuania.** The register gives consolidated texts with their dates. It is the
shortest adapter and the best result. The search by words works on exact word
forms, so the search by meaning matters more here.

**The Netherlands.** The yearly amounts are often in editors' notes inside the
consolidated text, which are kept and marked `[Red: …]`. Versions of 1 January
and 1 July are both loaded. Ministerial notices come from the Staatscourant.

## Annex D. Decision records

| ADR | Decision |
|--|---------------------|
| 0001 | Guidance can be cited, with a visible class |
| 0002 | Légifrance addresses are resolved through a browser when needed |
| 0003 | Regions are child jurisdictions, and the search follows the parameter's region |
| 0004 | Only the worker executes; it is fed by a job table in PostgreSQL |
| 0005 | Analysts edit metadata only, and the export is a change set |
| 0006 | Collective agreements are evidence |
| 0007 | One model of legal instruments across countries |
| 0008 | Phoenix is the observability backend |

They are in `docs/adr/`. The decision log, D-001 to D-020, is in
`07_risks-and-decisions.md`.

## Annex E. Where to find more

| Topic | Document |
|-------------|-----------------|
| Set-up and daily commands | `README.md`, `CLAUDE.md` |
| Database and ingestion | `Nomotheca-RAG/12_ingestion-architecture.md` |
| Workflow and applications | `Nomoscope-agentic-workflow/CLAUDE.md` |
| Worker | `Nomergon-worker/README.md` |
| MCP server | `mcp-server/ARCHITECTURE.md` |
| Benchmark, all runs | `docs/jrc_models_benchmark.md` |
| Hosting | `docs/it_needs_for_deployment.md`, `docs/podman.md` |
| Audits | `docs/security_audit.md`, `docs/code_audit.md` |
| Sources in other countries | `Nomotheca-RAG/EU_sources_survey.md` |

## Annex F. Glossary

| Term | Meaning here |
|------|---------------------|
| ADR | Architecture decision record: one decision, its context and its consequences |
| Change set | The file of accepted changes exported for EUROMOD |
| Consolidated text | An act with all its later amendments included |
| Embedding | A list of numbers such that passages with close meanings get close numbers |
| Golden case | A parameter whose expected value and source were set by hand |
| Job | A row asking the worker to do something |
| MCP | Model Context Protocol: how an AI assistant calls external tools |
| Panel | The 250 parameters used to compare models |
| Passage (chunk) | Up to 6 000 characters of one article: the unit searched and quoted |
| RAG | Retrieval-augmented generation: search first, then let the model read only what was found |
| Routing | The outcome given to a review item (section 7.2) |
| Scout | The step that looks for a missing act on the official portals |
| System year | A EUROMOD policy year |
| Trust class | Evidence, guidance or context |
