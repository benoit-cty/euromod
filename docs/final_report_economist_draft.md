# Nómos: Final report

**Draft of 15 December 2026.**

This version is for readers who use or maintain EUROMOD and who do not need the
engineering. It describes the system in a few pages and spends most of its
length on one question: how well does it work, and how do we know?

## Summary

- **What was built.** A prototype that reads the tax and social legislation of
  five countries (France, Spain, Ireland, Lithuania, the Netherlands) and, for
  one EUROMOD parameter and one system year, proposes the value together with
  the sentence of the law that states it. An analyst accepts or rejects each
  proposal. Nothing is written into EUROMOD without that decision.
- **How it was tested.** The system was asked to redo the 2024 → 2025 update
  without seeing the 2025 values, on 250 parameters (50 per country). Its
  answers were compared with the values EUROMOD's teams entered. The comparison
  is made by code, not by a language model.
- **Main result (8 December 2026, reference model).** Of 100 parameters that
  are set by legislation, the system proposes the right value with its legal
  quote for **71**, proposes a wrong value for **7**, and leaves **22** to the
  analyst.
- **The country matters more than the model.** The share ready to accept goes
  from 85–87 % in Lithuania to 38–51 % in Ireland. Between the three language
  models compared, the gap over the five countries is 4 points.
- **A model JRC can host is close to GPT.** Qwen3.8-27B reaches 68 % against
  71 % for GPT, with fewer wrong proposals (11 against 17).
- **No invented source.** A proposal whose quote is not in the stored law,
  character for character, is refused by code. The errors that remain are real
  quotes from the wrong text.
- **A by-product.** The runs point to about twenty values where EUROMOD seems
  to differ from the law. None has been checked by a person yet.
- **What is not known.** How much analyst time this saves. Checking a proposal
  is faster than finding the value, but the time was not measured.

## 1. The problem

Every year, EUROMOD's country teams read the new finance acts, decrees and
codes in their own language and type the changed figures into the model: tax
bands, benefit amounts, contribution rates. EUROMOD holds about 17 000
parameters over 27 countries. No record links a parameter to the article it
comes from, so the search starts again each year, ar least for now.

The contract asked whether part of this work can be automated, and asked for a
measurement and not a demonstration. Two facts frame what follows:

- **Not every parameter is in the law.** Some are set by the national team,
  some are derived inside the model. No reading of legislation can produce
  them. The system has to recognise these and step aside.
- **A wrong figure with a convincing source is worse than no figure.** An
  analyst who gets nothing looks the value up, as today. An analyst who gets a
  wrong value with a plausible quote may accept it. The design and the
  evaluation both follow from this asymmetry.

## 2. How it works

![The six steps from the law to a proposed value](econ_pipeline.svg)

**A library of law (steps 1 and 2).** The official texts of each country are
downloaded from the national portals and stored article by article. Each
article is kept in all its versions, with the dates each version is in force,
in its original language. This allows the question "what did the law say in
2025?" to be answered, which a web search cannot do reliably. The library is
built once per country and extended when a parameter needs an act it does not
hold.

**A proposal for one parameter and one year (steps 3 to 5).** The system
searches the library for the passages that may state the parameter. A language
model reads them and answers with a value, the date it takes effect, and the
exact sentence that states it. Or it answers "not found". The answer is then
checked:

- The quoted sentence must be found, character for character, in the article
  the model cites. This check is done by code. A model cannot talk its way
  past it.
- The dates must fit the system year.
- If the value is computed (a monthly amount from a yearly one), the
  arithmetic is redone from the quoted figures.
- A second reading by a language model checks that the quote really states
  this parameter, and not a neighbouring one.

A proposal that fails is sent back with the reason. If it still fails, there
is no proposal.

**A decision by a person (step 6).** The proposal appears in a review
application next to the value EUROMOD holds, with the quote highlighted in the
source text. The analyst accepts, corrects, rejects, or sends the parameter to
the national team. Each decision is recorded with its author. Accepted changes
are exported as a list for EUROMOD; the system never edits EUROMOD's files.

![Review screen: the value EUROMOD holds, the value found in the law, the quoted sentence and the Accept / Reject buttons](screenshots/Screenshot%20From%202026-11-10%2018-57-00.png)

*The review screen. Here the Spanish law confirms the value EUROMOD holds
(a three-day waiting period). The sentence of the act that states it is shown
under "What the law says", and the passages the system read are listed below.*

![Overview screen: proposals waiting, and the state of each country](screenshots/2026-12-15-homepage.png)

*The overview: how many proposals wait for review, and which countries are
loaded.*

The library can also be used on its own. An analyst can search it, or ask a
question in a chat window and get an answer where each statement points to the
article behind it.

![Search screen of the legislation library](screenshots/Screenshot%20From%202026-11-10%2019-00-36.png)

*Searching the library for the French «contribution différentielle sur les
hauts revenus», as the law stood on a chosen date.*

**It is not a complete law database:** it holds the fiscal and social texts
the EUROMOD parameters of five countries need. So "not found" can mean "not in
the law" or "not in our library", and the evaluation below cannot always tell
the two apart.

### 2.1 How legislation is stored and labelled

The library is one database. On 15 December 2026 it holds about 3 800 texts,
cut into 328 000 passages:

| Country | Texts held |
|---|---|
| France | 1 468 |
| Spain | 1 288, of which 539 from the autonomous communities |
| Ireland | 422 |
| The Netherlands | 377 |
| Lithuania | 273 |

A text is stored at three levels, and each level answers one question:

| Level | Example | Question it answers |
|---|---|---|
| The article | Article 197 of the French tax code | Where is the rule? An article keeps its identity for good. |
| The version | Article 197 as in force from 16 February 2025 to 21 February 2026 | What did it say on a given date? Two versions of one article cannot cover the same day: the database refuses it. |
| The language | The French original, and an English machine translation | In which language is it read? |

Every version also records the file it was read from: the address on the
official portal, the day it was downloaded, and a copy of the page. A figure
shown to an analyst can always be traced back to what the portal published.

Each text then carries four labels. They decide what the system may do with
it.

- **Country and region.** A regional act is filed under its region (Aragón,
  Asturias), not under Spain as a whole. A parameter of Aragón is searched in
  national law and in Aragón's law only. Without this, a real quote from
  Asturias's decree could "support" Aragón's value, and no check would see it.
- **Dates in force.** Each version has a start and an end. A search for system
  year 2025 reads only the versions in force in 2025.
- **Kind of text**: code, act, decree, ministerial order, collective
  agreement, circular. The level follows who made the text, not what it is
  called.
- **How far it can be trusted as a source.** There are three classes:

| Class | What it holds | Texts | Use |
|---|---|---|---|
| Evidence | Laws, decrees, orders, collective agreements | 3 501 | Can be quoted in support of a value |
| Guidance | Circulars and notes of an administration | 323 | Can be quoted, and the proposal is marked "guidance" for the analyst |
| Context | The EUROMOD Country Reports | 5 | Never quoted. They describe the model, so using them as proof would be circular. They only help to word the search. |

The original text is the only one that counts. The English translation is
there to help the reviewer read a Lithuanian or Dutch article; the quote is
always checked against the original.

### 2.2 How the right passage is found: RAG and embeddings

A language model cannot be given 328 000 passages, and it should not be asked
for a tax rate from memory: it would answer, and nothing would show where the
figure comes from. The usual solution has a name, **RAG** (retrieval-augmented
generation): first *retrieve* the few passages that may hold the answer, then
let the model read those passages and nothing else. The model works with the
book open, and every answer can point to a page.

The quality of a RAG is the quality of its search. Here two searches run side
by side, because each fails where the other works:

| Search | How it works | Good at | Weak at |
|---|---|---|---|
| By words | Finds the passages that contain the words of the query, as a library catalogue does | Exact terms: an article number, the name of a benefit | Wording that differs: the query says "minimum wage", the act says «minimalioji mėnesinė alga» |
| By meaning | Compares *embeddings* (below) | The same idea in other words, or in another language | Exact figures and references |

An **embedding** is a list of 1 024 numbers that a small model computes for a
passage. It works like coordinates on a map: two passages about the same
subject get nearby coordinates, whatever their words and whatever their
language. The query is given coordinates in the same way, and the search
returns its nearest neighbours. The model used (BGE-M3) is open, covers the
five languages.

Each search returns its 50 best passages. The two lists are merged by rank: a
passage placed high in both comes first. About 15 passages go to the language
model. Before any ranking, the labels of section 2.1 filter the library: right
country and region, in force in the year asked, and not a Country Report.

Three additions matter for EUROMOD's task:

- **Last year's source is read again.** If the 2024 value came from a given
  article, the 2025 version of that article is put in front of the model.
- **References are followed.** When an article says "the amount set by decree
  under section 290", the decree is fetched too.
- **A missing act is looked for.** If nothing is found, the system searches
  the official portal of the country, adds the act to the library, and
  searches again. A web result is a lead, never a proof: only the stored text
  can be quoted.

Retrieval is also where the system most often fails. When a run ends in "not
found", the usual cause is that the act was not in the library or the right
article did not reach the 15 passages, not that the language model misread it
(section 4.4).

### 2.3 The parts of the system

![Nómos architecture: the law on the left, the worker that builds the library and prepares proposals, the database in the middle, the analyst's application on the right](nomos-architecture-light.png)

*The whole system. One background service (the worker) downloads the law,
computes the embeddings, calls the language model and runs the evaluation.
Everything it produces goes into one database. The analyst's application reads
that database and records decisions; it runs no model and holds no access key.
Only accepted values leave, as a list of changes for EUROMOD.*

## 3. How it was evaluated

### 3.1 The test: last year's update, with the answer hidden

![The blind test: the system sees the values up to 2024 and is scored against EUROMOD's 2025 value](econ_blind_test.svg)

The test reproduces the task of a country team. For each parameter the system
receives what EUROMOD held up to system year 2024. The 2025 value is removed
before the run. The system searches the law in force in 2025 and proposes a
value. Only then is the proposal compared with the 2025 value that EUROMOD's
team entered.

Three choices deserve a word.

- **The reference is EUROMOD itself.** The 2025 values were entered and
  validated by the national teams, so they are the best available answer key,
  and they exist for every parameter at no cost. The price is that EUROMOD can
  be wrong, or can follow a convention the law does not state (a rounded
  figure, a mid-year average). Section 5 comes back to this.
- **The comparison is made by code.** Two numbers are equal or they are not,
  once units, periods (monthly, yearly) and EUROMOD formulas are brought to
  the same form. No language model is asked whether an answer is "good". A
  judge of that kind would add its own errors to the measurement and would
  make two runs hard to compare.
- **Unchanged parameters are part of the test.** Most parameters do not change
  in a given year. A system that announces changes everywhere would be
  useless, so confirming a value with a quote counts as much as finding a new
  one.

### 3.2 Which parameters

Three sets of parameters exist. Only the third is used to compare models.

| Set | Size | Answer key | Used for |
|---|---|---|---|
| Hand-checked set | 113 parameters over the five countries | A value a person verified against the law | Checking that a change in the software did not break a known hard case |
| Whole country | Every parameter of one country (France 345, Lithuania 117) | EUROMOD's 2025 value | The full picture for one country. France only takes up to 7 hours |
| **Panel** | **250: 50 per country** | EUROMOD's 2025 value | **Comparing models and reporting results** |

The panel is a stratified random draw, fixed once. Each country's 50
parameters keep that country's own share of changed and unchanged values, so
the panel score estimates the whole-country score. Every model gets the same
250 parameters.

The five countries differ a great deal in how much moves from one year to the
next, which matters when reading the results:

| Country | Changed or new in 2025 | Unchanged | Not set by legislation |
|---|---|---|---|
| The Netherlands | 40 | 10 | 0 |
| France | 27 | 22 | 1 |
| Ireland | 11 | 36 | 3 |
| Spain | 9 | 40 | 1 |
| Lithuania | 7 | 40 | 3 |
| **Panel** | **94** | **148** | **8** |

The 8 parameters not set by legislation are kept out of the rates below. That
leaves 242.

![A screen listing the hand-checked cases, each accepted or rejected by a reviewer](screenshots/Screenshot%20From%202026-11-10%2019-03-24.png)

*The hand-checked set in the review application. Each case records the
expected answer, where it comes from, and who verified it.*

### 3.3 Two numbers

Each parameter ends in exactly one of three places. The figure follows the
242 parameters through one run.

![How the 250 parameters of one run are counted, down to the two headline numbers](econ_outcomes.svg)

- **Ready to accept** is the share of parameters set by legislation for which
  the system proposes the right value with its legal quote. It answers: how
  much of the yearly update can the system prepare?
- **Wrong proposals** is the share of the proposals made whose value differs
  from EUROMOD's. It answers: when the system proposes something, how often
  should I distrust it?

The two must be read together. In the terms of a statistical test, the first
is the power of the system and the second its false-positive rate, and one can
always be improved at the cost of the other: a system that proposes only when
it is certain makes few errors and helps little.

Whatever is neither ready nor wrong is **left to the analyst**: the system
found nothing, or its own checks refused its proposal. A refused proposal is
never counted as a success, even when its value happens to be right.

One special case: when the system follows the law and EUROMOD is exactly one
cent or one euro away from the figure in the quoted text, the case counts as
ready to accept and is listed as a finding for the national team.

## 4. Results

### 4.1 The panel, three models

Runs of 8 December 2026, on the current version of the software. GPT is the
reference; JRC cannot use it in production. Qwen3.8-27B is an open model that
JRC's own service (GPT@JRC) offers. GLM-5.3-FlashX-Legal is a third model for
comparison. It is not the GLM model GPT@JRC offers, which has not been run on
the panel.

![Ready to accept, wrong proposals and left to the analyst, for three models and five countries](econ_results_panel.svg)


Three readings:

1. **On "ready to accept" the three models cannot be ranked.** Nine parameters
   of 242 separate the highest from the lowest.
2. **On wrong proposals they can.** GLM Legal proposes more often and is wrong
   more often: 30 wrong proposals against 17 and 11. It trades abstentions for
   errors, which is the wrong trade for this task.
3. **Qwen is the cautious one.** It leaves more to the analyst and makes the
   fewest errors. Of the two models that are not GPT, it seems the better choice
   for JRC.

### 4.2 The country matters more than the model

| Ready to accept | GPT | Qwen3.8-27B | GLM-5.3-FlashX-Legal |
|---|---|---|---|
| Lithuania (47) | 85 % | 87 % | 85 % |
| France (49) | 88 % | 76 % | 88 % |
| Spain (49) | 76 % | 61 % | 69 % |
| The Netherlands (50) | 68 % | 66 % | 66 % |
| Ireland (47) | 38 % | 51 % | 51 % |

The spread between countries is about 50 points. The spread between models
within a country is 2 to 15 points. The reason is in how each country
publishes its law, not in the language:

| Country | What explains the score |
|---|---|
| Lithuania, France | The portals publish consolidated texts: one article, kept up to date, with its dates. The current figure is in one place. |
| Spain | The national texts are consolidated. The yearly budget acts of the autonomous communities, where the regional amounts are, are held only in part. |
| The Netherlands | Most amounts are indexed each year and published in notes or in the official journal, and several parameters are computed from figures in three or four acts. No single text states them. |
| Ireland | Acts are published as passed. A figure sits in the Finance Act of the year it last changed, and nothing says it is still in force. The system finds it and then, correctly cautious, declines to propose it. |

Without Ireland, ready to accept is 79 % for GPT, 77 % for GLM Legal and 72 %
for Qwen.

### 4.3 Changes are harder than confirmations

The value of the tool is in the parameters that change. Of the 94 parameters
of the panel that changed or were new in 2025, the proposed value equals
EUROMOD's for 66 with GPT (70 %), 64 with GLM Legal (68 %) and 56 with Qwen
(60 %). This is where Qwen pays for its caution.

### 4.4 A whole country, and the effect of the library

On every French parameter with a 2025 value (345, of which 340 are set by
legislation), with the same language model eight days apart:

| France, all parameters, GPT | Ready to accept | Wrong proposals |
|---|---|---|
| 16 November | 69 % (235 of 340) | 13 of 248 |
| 24 November | 83 % (282 of 340) | 14 of 296 |

The 14 points were gained without changing the model. They came from texts
added to the library, from repairs to how texts are read and dated, and from
clearer instructions. The same happened in Ireland on the panel, from 28 % to
40 % in a week. **The practical conclusion is that, at this stage, effort
spent on the library of law pays more than a better language model.**

### 4.5 What a wrong proposal looks like

No run produced an invented quote, because the check on the quote makes that
impossible. The wrong proposals are of another kind: a real sentence from a
real act that is not the right one. The patterns seen:

- the figure of an old amending act, since replaced;
- the right article, the wrong row of its table;
- the amount after a revaluation later in the year, when EUROMOD holds the
  earlier one;
- the general rule proposed for a special group (the tax credit of the
  working-age population offered for pensioners).

Nine parameters are wrong with all three models, and on eight of them the
three models give exactly the same answer. For the Spanish `$tscft_ee_rate5`,
all three propose 0.0019 where EUROMOD holds 0.0015. Three independent models
agreeing against EUROMOD points to the text, to the definition of the
parameter, or to EUROMOD's value. These nine are the first to give to a
person.

### 4.6 Findings for the national teams

Because the system reads the law independently, it sometimes disagrees with
EUROMOD for a reason worth looking at. The runs produced, among others:

- France: 17 values where EUROMOD is one euro or one cent from the figure in
  the quoted law;
- Ireland: `$bunct_Rate3`, 191.9 in EUROMOD, 191.10 in the Act;
- the Netherlands: the maximum premium wage, € 75 864 in the 2025 regulation,
  75 860 in EUROMOD; the average health premium, € 1 880 in the regulation's
  note, 1 905 in EUROMOD; four social-assistance amounts typed with a space
  («1345. 45»), which cannot be read as numbers.

**None of these has been checked by a person.** They are leads, not errors.

### 4.7 Time and cost

| Panel of 250 parameters | GPT | Qwen3.8-27B | GLM-5.3-FlashX-Legal |
|---|---|---|---|
| Time per parameter | 55 s | 2 min 22 | 4 min 52 |
| Whole run | 59 min | 2 h 32 | 5 h 13 |
| Cost | not measured | about 15 USD | about 17 USD |

A whole country is a few hours and between a few dollars and about twenty. The
times are those of commercial hosting services; speed on JRC's own servers was
not measured. Cost is not what limits the use of the tool.

Two other models were tried and do not work on this task (Mistral Small 3.2,
Gemma 4 31B): they do not return an answer in the required form on long legal
texts.

## 5. How far to trust these numbers

- **One run per model.** Two runs of the same model differ by about 2 points
  per country. A gap of that size between two models means nothing. The gaps
  between countries, and GLM Legal's higher number of wrong proposals, are
  well outside this noise.
- **50 parameters per country.** One parameter is 2 points. Country figures
  are indications, not estimates with a narrow interval.
- **"Wrong" means "different from EUROMOD".** Section 4.6 shows that EUROMOD
  is sometimes the one that differs from the law. The rate of wrong proposals
  is therefore an upper bound on real errors. No wrong proposal has yet been
  checked against the law by a person.
- **The test certifies the value and the quote, not the date.** A right value
  proposed with the wrong start date counts as ready.
- **Every parameter weighs the same.** An income-tax band and a rarely used
  ceiling each count for one. The numbers do not say how much of the simulated
  revenue or of the distributional result is covered.
- **One year.** Only the 2024 → 2025 update was tested. A year with a large
  reform may behave differently.
- **The reference model is checked by a second, stronger model; the other two
  check themselves**, as they would on a server that hosts a single model. The
  comparison is of realistic set-ups, not of models in identical conditions.
- **The models did not run at JRC.** The contractor has no access to the JRC
  network, so the open models were called through a commercial service.
- **Analyst time was not measured.** "Ready to accept" counts parameters. To
  turn it into hours saved, one needs the time to check a proposal against the
  time to find a value, and the cost of an accepted error. A small timed trial
  with two or three analysts would give it.


## 6. What this means

**For the yearly update.** On countries with consolidated law, the system
prepares four parameters in five, each with the sentence that justifies it,
and the analyst's work on those moves from searching to checking. Over the
five countries, one proposal in eleven (GPT) to one in sixteen (Qwen) is
wrong, and nothing marks which, so review cannot be skipped. For the remaining fifth, and for much of Ireland, the work
is as today.

**For the choice of a model.** An open model that JRC hosts gives results
close to the commercial reference. The choice of model is no longer the main
question.

**For EUROMOD itself.** A record of which article states which parameter did
not exist before. Each accepted proposal adds one line to it, and each
disagreement between the law and the model is a value to look at again.

## Where to find more

| Topic | Document |
|---|---|
| All runs, per model and country, with run identifiers | [jrc_models_benchmark.md](jrc_models_benchmark.md) |
| The technical report (architecture, deployment at JRC) | [final_report_draft.md](final_report_draft.md) |
| Vocabulary | [vocabulary.md](vocabulary.md) |
| The figures of this report | `python docs/econ_report_figures.py` |

### Words used in this report

| Word | Meaning here |
|---|---|
| System year | A EUROMOD policy year. The test updates system year 2024 to 2025. |
| Set by legislation | A parameter whose value is stated in a legal text, as opposed to one set by the national team or derived by the model. |
| Proposal | A value the system stands behind: found in the law, with a quote, all checks passed. |
| Ready to accept | A proposal whose value equals EUROMOD's (or is one cent or one euro from it, the law being the other figure). |
| Wrong proposal | A proposal whose value differs from EUROMOD's. |
| Left to the analyst | No proposal: nothing found, or refused by the checks. |
| Consolidated text | The version of an act that includes all later amendments, as opposed to the act as first passed. |
| Language model | The kind of software behind ChatGPT. Here it reads the retrieved passages and writes the proposal. |
| RAG | Retrieval-augmented generation: search the library first, then let the language model read only the passages found. |
| Embedding | A list of numbers computed for a passage, such that passages with a similar meaning get similar numbers. Used to search by meaning. |
| Passage | A piece of an article, about one page at most, the unit that is searched and quoted. |
| Evidence, guidance, context | The three trust classes of a text: quotable law, quotable administrative guidance, and background that is never quoted. |
