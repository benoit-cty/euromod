---
status: accepted
date: 2026-11-30
---

# One model of legal instruments across countries

Eight countries' law now sits in one store, and the words for its pieces do not line up. On
30 Nov 2026 the Irish statutory instruments showed three places where the store had folded
distinct facts into one:

- **Form was taken for level.** `docs/vocabulary.md` put "Statutory Instrument" at the
  government-regulation level and "Ministerial regulation" one level down. In Ireland an S.I. is
  the publication form of nearly all secondary legislation. The Government makes some of them,
  but most of the welfare, PRSI and HAP regulations are made by a Minister, which is the
  ministerial-order level.
- **Provisions had one name.** Every S.I. provision was cited «reg. N», but the 1996 PRSI
  regulations number *articles* («90. (1) Subject to article 91 …»), Orders number articles,
  Rules number rules and Schemes number paragraphs. A reviewer saw «reg. 90» where the law says
  «article 90».
- **The parent act was dropped.** An S.I. opens with the power it is made under: «in exercise of
  the powers conferred on her by sections 4 and 290 of the Social Welfare Consolidation Act 2005
  (No. 26 of 2005)». The parser cut the text after those enacting words and kept none of them.
  When an Act left an amount «as may be prescribed», nothing led from its section to the S.I.
  that prescribes it.

We decided on one model with six separate concepts. Each country maps onto it in its own words.

## The model

1. **Instrument form.** The country's own name for the kind of document: Act, S.I., *loi*,
   *décret*, *arrêté*, *wet*, *AMvB*, *ministeriële regeling*, *ley*, *real decreto*, *orden*,
   *įstatymas*, *nutarimas*, *įsakymas*, *seadus*, *määrus*, *laki*, *asetus*, *legge*,
   *decreto legislativo*. Stored in `instruments.instrument_type`.
2. **Norm level.** Where the instrument sits in the hierarchy of norms (`NormLevel`): statute,
   government regulation, ministerial order, collective agreement, administrative guidance,
   other.
   - **It follows the maker, not the form.** An Irish S.I. made by the Government is a
     government regulation, and one made by a Minister or a body such as the Revenue
     Commissioners is a ministerial order. An Estonian *määrus* likewise is a *Vabariigi
     Valitsuse määrus* or a *ministri määrus*.
   - **Some forms already tell the level.** A French *décret* and *arrêté* differ in both form
     and level.
   - **Storage:** `instruments.metadata.norm_level`, set by the adapter. It becomes a column once
     a second adapter sets it (the JSONB discipline of the ingestion architecture).
   - **Contributed documents:** the reviewer still states the level, as before (the glossary's
     **Kind**).
3. **Provision.** The numbered unit of an instrument, named in the instrument's own term:
   - section: Irish Acts;
   - regulation, article, rule or paragraph: Irish S.I.s, each instrument its own;
   - article: FR, ES, NL, IT;
   - *straipsnis* and *punktas*: LT;
   - § (*paragrahv*, *pykälä*): EE, FI.

   The citation uses that term. The unit's identity (its path and national id) does not, so a
   corrected term changes no identity.
4. **Text state.** Either *consolidated*: the text in force on a date, with dated versions
   chained (LEGI, BOE consolidated, BWB, TAR, Riigi Teataja, Finlex, Normattiva, the Law Reform
   Commission's revised Acts). Or *as made* (as published): Irish Acts as enacted, Irish S.I.s,
   the Staatscourant, BOE's daily gazette, the JORF. An as-made text keeps its wording; what
   later changed it is a relation, not a new version.
5. **Relations between instruments**, each dated by when it takes effect:
   - **implements**: a delegated instrument points to the parent act's provision that empowers
     it. How each country states it:

     | Country | Enabling words |
     |---|---|
     | IE | «in exercise of the powers conferred … by section 290 of the … Act 2005 (No. 26 of 2005)» |
     | FR | «Vu le code de la sécurité sociale, notamment son article L. 531-2» |
     | NL | «Gelet op artikel 2.10 van de Wet …» |
     | ES | «en desarrollo de …», «habilitación … disposición final …» |
     | LT | «Vadovaudamasi … įstatymo … straipsniu» |
     | EE | «… seaduse § … alusel» |
     | FI | «… lain … §:n nojalla» |
     | IT | «Visto l'articolo …» |

   - **amends** and **inserts**: to the provision, when the source names one.
   - **repeals**: ends the repealed instrument's validity on the day the repeal takes effect, and
     never without a date (`core/status.py`).
   - **corrects**, **codifies** and **cites**, as the schema already lists.
6. **Source-trust class**: evidence, guidance or context (ADR 0001). It is separate from all of
   the above: an S.I. is evidence, like an Act.

## Rules

- **Never infer the level from the form alone.**
- **A citation names the provision in the instrument's own words.**
- **Record the parent-act link whenever an instrument states its enabling provision.** Point it
  at the provision when one is named, and keep an unresolved parent as text.
- **Retrieval follows the parent link down.** When a parent provision is among the hits, the
  instruments made under it join them (`retrieval.delegated_instruments`, method `delegated`),
  next to France's text-reference following (`retrieval.implementing_acts`).
- **Every relation carries the date it takes effect.** Nothing is closed or ranked by a relation
  without one.

## Consequences

- **Done for Ireland (30 Nov 2026).** The S.I. parser (`countries/ie/enabling.py`) now records:
  - the maker and the level: 449 of the 459 S.I.s held are ministerial orders, 1 a
    government regulation, 9 unread;
  - the provision term, read from the instrument's own text («In this article», «Regulation 3 of
    these Regulations», a bare «in article 5» counting less, quoted inserted text not at all) and
    falling back on its title. The social welfare regulations number articles, amending ones
    included (S.I. No. 534 of 2024 says «In this article» of its own article 4): 314 S.I.s cite
    «art.», 124 «reg.», 20 «para.», 1 «r.». A held unit is renamed in place on reparse; its id,
    national id (`<si>/reg_<n>`) and path stay;
  - the enabling words, as one `implements` relation per parent section, dated from the S.I.'s
    commencement: 1 135 relations from 453 S.I.s; 872 reach a held section, 82 a held Act whose
    section was inserted later (the revised Act holds it), 181 an Act we do not hold (Student
    Support Act 2011, National Minimum Wage Act 2000), kept as text. An Act named by its title
    alone («… of the Social Welfare Consolidation Act 2005 ,», 43 relations) is looked up by title
    when loaded (`InstrumentRelationIR.to_title`, `to_provision`).

  A Law Reform Commission revised Act records `codifies` to the Act it restates, so a hit on «…
  Act 2005 (Revised), s. 290» counts as s. 290. Retrieval follows the relations for any country
  whose parser emits them (`nomoscope_workflow.delegated`, at most 2 chunks per instrument and 6
  in all, nearest to the query; prompt 0.19.0 marks them «MADE UNDER A RETRIEVED PROVISION»). On
  the 33 Irish re-run cases it brings the HAP regulations, the 2020 LPT order, the 2024
  pay-related benefit regulations and art. 83 of the 1996 PRSI regulations. The Legislation
  Directory's repeals and amendments were recorded the same day, now pointing at the provision by
  its national id (`to_unit`), whatever term the S.I. uses.
- **To do for the other countries,** one adapter at a time: read the enabling clause listed
  above and the maker. Their consolidated sources already give dated versions.
- **The country-neutral parts stay country-neutral:** the relation types, the date rule, the
  retrieval that follows `implements`, the citation rule. Only the patterns live in the
  adapters.

## Considered options

- **Keep one instrument type per level.** Rejected: an Irish S.I. would need two types for one
  form, and the maker, not the form, decides.
- **Rewrite the as-made text with its amendments,** consolidating it ourselves. Rejected for now:
  the Legislation Directory names the amending provision but does not give the new wording in a
  form we can apply without error. The relation puts the amending text in view instead, and the
  verbatim-quote check applies to it unchanged.
