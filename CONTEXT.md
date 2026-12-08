# Nómos

Assisted update of EUROMOD fiscal parameters from legislation: a legislation store (Nomotheca),
an agentic proposal workflow with a human validation UI (Nomoscope), an evaluation pipeline
(Nomokrisis) and the worker that executes every model-bound job (Nomergon), all sharing one database. This file is the opinionated glossary; the wider reference
with pointers into the code is [vocabulary.md](docs/vocabulary.md).

## Language

### Corpus

**Instrument**:
A law, code, act, order or other document stored as one citable whole in the legislation store.
_Avoid_: text, act (as a generic), document (when the stored whole is meant)

**Contributed document**:
A document a reviewer adds by hand, from a URL or a file, outside any country adapter. It becomes an instrument like any other.
_Avoid_: upload, manual document, external document, attachment

**Known official source**:
A national legal portal whose URLs a country adapter can turn into its own national id, so the document is ingested by that adapter instead of as a contributed document.
_Avoid_: recognised URL, native source

**Country Report**:
The EUROMOD document describing a country's modelled tax-benefit system for one release. It describes the model, not the law.
_Avoid_: CR corpus, report

**Kind**:
What a document is in the hierarchy of norms, stated by the reviewer for a contributed document: statute, government regulation, ministerial order, administrative guidance, or other. Each jurisdiction labels these in its own words (loi, décret, arrêté, circulaire, doctrine…).
_Avoid_: type, nature, category

**Instrument form**:
The country's own name for the kind of document: Act, statutory instrument, loi, décret, arrêté, wet, AMvB, ley, real decreto, orden, įstatymas, nutarimas, seadus, määrus, laki, legge… (`instruments.instrument_type`). Not a level: see [ADR 0007](docs/adr/0007-one-model-of-legal-instruments-across-countries.md).
_Avoid_: kind (the level a reviewer states), category

**Norm level**:
Where an instrument sits in the hierarchy of norms: statute, government regulation, ministerial order, collective agreement, administrative guidance, other. Decided by who made the instrument, not by its form: an Irish statutory instrument is a government regulation when the Government makes it and a ministerial order when a Minister does. For a contributed document it is the **Kind** the reviewer states.
_Avoid_: rank, tier, authority

**Statutory instrument**:
The Irish form of secondary legislation (regulations, orders, rules, schemes), published as made and never consolidated by its publisher; `2024/si/747`. Its level follows its maker.
_Avoid_: SI as a level, regulation (as the generic)

**Provision**:
The numbered unit of an instrument, named in the instrument's own words: section, regulation, article, rule, paragraph, straipsnis, §. A citation uses that word; the unit's identity does not depend on it.
_Avoid_: article (as the generic), clause (as the generic)

**As made**:
An instrument held in the wording it was made or published in, its later amendments recorded as relations rather than applied (Irish Acts and statutory instruments, the Staatscourant, BOE's daily gazette). Opposite of **consolidated**: the text in force on a date, versions dated and chained.
_Avoid_: original, raw, unconsolidated

**Parent act**:
The act whose provision empowers a delegated instrument to exist, named in the delegated instrument's enabling words («in exercise of the powers conferred … by section 290 of the Social Welfare Consolidation Act 2005»; «Vu le code…, notamment son article…»; «Gelet op artikel…»). Recorded as an `implements` relation from the delegated instrument to that provision.
_Avoid_: base act, mother act, enabling act (as the relation's name)

**Amending instrument**:
An instrument (or provision) whose purpose is to change another — the **principal instrument** it amends. Its text states the principal's provision as of that amendment; a later amendment may have changed it since.
_Avoid_: modifying act, change act

**Child jurisdiction**:
A sub-national jurisdiction filed under its country (`ES-AR` under `ES`, ISO 3166-2 code, `jurisdictions.parent_id`). Spain's autonomous communities are the first; a regional act is an instrument of its community, never of the country.
_Avoid_: region (as a jurisdiction), regional tag, sub-country

**Jurisdiction scope**:
The list of jurisdiction codes one run may retrieve evidence from: the country alone for a national parameter, the country plus the parameter's own child jurisdiction for a regional one. Never the whole tree.
_Avoid_: country filter, region filter

**Region key**:
The NUTS-2 code a regional EUROMOD parameter carries in its name (`$bsarg_rg24_*` → `ES24`), read off the name and mapped to the child jurisdiction through the database. Not curated: EUROMOD's naming convention already states it.
_Avoid_: region code (ambiguous with ISO), rg token

### Trust

**Source-trust class**:
What a document's text may be used for: *evidence*, *guidance* or *context*. Every instrument has exactly one.
_Avoid_: tier, authority level, source type

**Evidence**:
Text that a proposal may cite in support of a value. National legislation is evidence.
_Avoid_: proof, source

**Guidance**:
Text a proposal may cite, but which is not the law: circulars, administrative doctrine, official commentary. A value supported only by guidance is shown as such to the reviewer.
_Avoid_: doctrine (as the class name), secondary source, soft law

**Context**:
Text that may inform how a question is framed but may never be cited in support of a value. Country Reports are context.
_Avoid_: background, reference material

**Supporting extract**:
The passage a proposal quotes from a chunk, which must appear character for character in that chunk.
_Avoid_: quote, snippet, evidence text

### Time

**Validity**:
The date range during which one version of a legal unit is the text in force. For a contributed document the reviewer states its start.
_Avoid_: effective period, in-force dates, applicability

**System year**:
The EUROMOD year a parameter value is stated for. EUROMOD applies that value to the incomes of the same year. For income-year parameters the law labels the same value with the previous year («impôt 2025 sur les revenus 2024»): the income year is the law's label, used to find the text, not the year of the incomes EUROMOD taxes.
_Avoid_: tax year, as-of year

### Roles

**Reviewer**:
The human who accepts or rejects proposals in the validation UI and who adds contributed documents.
_Avoid_: user, validator, operator, national team (a specific EUROMOD role)

**Metadata edit**:
A reviewer's correction of a parameter's unit, source type or language-keyed texts, made in the UI. It is recorded in `params.parameter_edits` and survives re-ingest. It never touches a parameter's identity or its values (ADR 0005).
_Avoid_: override, patch, curation (curation is the developer-owned YAML overlay)

**Change set**:
What goes back to EUROMOD: per changed parameter, the net metadata edits (`from` → `to`) and only the value rows a reviewer accepted as a change or edited. Nothing unchanged and no history (`params.euromod_change_set`).
_Avoid_: accepted records, full export

### Execution

**Job**:
One unit of work submitted for the worker to execute: a workflow run, an ingestion, an embedding build, a translation, an evaluation, the encoding of one query. Queued in the shared database with a priority, never started on the workstation.
_Avoid_: task, run (for server-side work), batch (as a noun), background process

**Job type**:
Which of the fixed set of work kinds a job is. The worker knows how to execute each type; the UI only knows how to describe it.
_Avoid_: kind (already means a document's place in the hierarchy of norms), command, subcommand

**Worker**:
The single process on the server that claims queued jobs and executes them. It is the only place that holds model credentials or loads a model, so the workstation holds neither.
_Avoid_: backend (ambiguous with the UI's Rust side), runner, agent, server (the machine, not the process)

**Workstation**:
The analyst's machine running the validation UI. It holds one credential, its database login, and executes no job.
_Avoid_: UI backend, client, laptop

**External finding**:
A value an analyst's own assistant found and submitted through the MCP server, under the analyst's login. It is the pending proposal of its parameter and system year, marked as an external assistant's; a human still decides.
_Avoid_: external decision, MCP result, auto-accepted value

### Evaluation

**Golden source**:
The curated statement, per country, of which parameters belong to the golden set and what the correct value and citations of each one are, established against the ingested act. Stored in the database; a case is built from it.
_Avoid_: selection file, golden_sources, ground-truth file

**Golden case**:
One evaluation case built from a golden source: a parameter, a system year, the expected value and the citations any correct pipeline may give. Verified by a reviewer before it counts.
_Avoid_: test case, sample, dataset entry

**Golden set hash**:
The content hash of the exact golden cases an evaluation run scored, recorded on the run so two runs are comparable without a git commit.
_Avoid_: dataset version, golden version
