# Harvesting Legislation — Source Strategy (Estonia)

*Companion to [`11_database-model.md`](11_database-model.md), [`12_ingestion-architecture.md`](12_ingestion-architecture.md) and the earlier analyses ([`Netherlands_sources_analysis.md`](Netherlands_sources_analysis.md) is the closest case, [`Lithuania_sources_analysis.md`](Lithuania_sources_analysis.md) the template). Question: where does the Estonian adapter get legal text from, and how does a paragraph get its true validity? Every finding below was verified by hand on 27 November 2026 against the live service, with read-only GET requests and no key; the requests are written out so they can be run again.*

---

## 1. Framing: what we need to ingest

Estonia has **one source for everything**: Riigi Teataja (RT, the State Gazette, `www.riigiteataja.ee`), published online only. It holds every act as published and every consolidated text ("terviktekst") with its validity period. Its FAQ states that the published texts have official legal force (as recorded in [`EU_sources_survey.md`](EU_sources_survey.md); the FAQ page itself is rendered by the web application and was not re-read here).

Fiscal parameters move through three channels:

1. **Amendments to the substantive acts.** Rates and amounts are in the act itself: the income tax rate in Tulumaksuseadus § 4, the basic allowance in § 23, the child allowance in Perehüvitiste seadus § 17. There is no annual omnibus finance act.
2. **A new Government regulation every year** for some amounts. The minimum wage is the clearest case: «Töötasu alammäära kehtestamine» is a new regulation each December, which repeals the previous one. It is never amended, so it has one text.
3. **The annual State Budget Act** («2025. aasta riigieelarve seadus»). The Country Report names it for the social tax minimum base and for the pensioner's living alone allowance («established in the annual state budget»). Not ingested yet, and what else it sets was not checked (§9).

What point-in-time retrieval must serve is the **consolidated text in force on a date**. RT calls one such text a *redaktsioon* (version). It republishes the whole act for every validity period.

The anchor acts, with the identifiers verified on 27 November 2026:

| Act | Abbreviation | Group (`terviktekstiGrupiID`) | Text in force on 27 Nov 2026 (`globaalID`) | Covers |
|---|---|---|---|---|
| Tulumaksuseadus | TuMS | 161969 | 109072026066 | income tax: rate (§ 4), basic allowance (§ 23), deductions |
| Sotsiaalmaksuseadus | SMS | 161985 | 116102026014 | social tax (33%), minimum base |
| Töötuskindlustuse seadus | TKindlS | 162491 | 130062026040 | unemployment insurance benefit and contributions |
| Kogumispensionide seadus | KoPS | 157541 | 116102026006 | funded pension contributions (2%, 4%, 6%) |
| Perehüvitiste seadus | PHS | 1035395 | 111072026059 | child, childcare, large-family, parental benefits |
| Sotsiaalhoolekande seadus | SHS | 1032355 | 130062026065 | subsistence benefit, pensioner living alone |
| Riikliku pensionikindlustuse seadus | RPKS | 153716 | 111072026061 | state pensions, pension age |
| Tööturumeetmete seadus | TöMS | 1056097 | 130062026038 | unemployment allowance from 2024 |
| Tööturuteenuste ja -toetuste seadus | TTTS | 159033 | repealed 1 January 2024 | unemployment allowance in 2022 and 2023 |
| Puuetega inimeste sotsiaaltoetuste seadus | PISTS | 159387 | 130062026020 | disability benefits |
| Ravikindlustuse seadus | RaKS | 162949 | 130062026028 | sickness and care benefits |
| Töölepingu seadus | TLS | 331584 | 103072026035 | basis of the minimum wage (§ 29) |
| Käibemaksuseadus | KMS | 163383 | 130062026129 | VAT rates |
| Alkoholi-, tubaka-, kütuse- ja elektriaktsiisi seadus | ATKEAS | 163125 | 103072026013 | excise rates |

They are the curated table `KNOWN_ACTS` in `countries/ee/acts.py`.

## 2. Candidate sources, evaluated

### A. The portal ✘ not a fetch source

`www.riigiteataja.ee` is an Angular application. **Any unknown path answers HTTP 200 with the same 61 752-byte HTML shell.** A status code proves nothing on this host; the adapter checks what the body is. Two consequences, both verified:

- The XML address that search results still print (`"url": "/akt/120122024005.xml"`) was retired on 1 June 2026 and now answers the shell with 200.
- A page URL (`/akt/109072026066`) carries no text: the application loads it from the API below.

The portal URL is recorded as the citation URL (`instruments.metadata.url`) and is where ids are harvested from.

### B. The documented open-data routes ✔ the fetch source

FAQ item 9 «Avaandmed» documents two keyless routes (as the survey records). Both are used; nothing else is, apart from robots.txt.

**Search** (the version list):

```
https://www.riigiteataja.ee/api/oigusakt_otsing/1/otsi?leht=1&limiit=500&lyhend=TuMS
```

Parameters verified: `leht` (page), `limiit` (page size), `lyhend` (abbreviation), `pealkiri` (title), `dokument` (kind: `seadus`, `määrus`), `valjaandja` (issuer), `kehtiv` (in force on a date). The answer is JSON:

```json
{"staatus": "OK", "paring": "/otsi",
 "metaandmed": {"kokku": 107, "leht": 1, "limiit": 500},
 "aktid": [{
   "globaalID": 120122024005, "terviktekstID": 161969,
   "pealkiri": "Tulumaksuseadus", "lyhend": "TuMS",
   "kehtivus": {"algus": "2025-01-01", "lopp": "2025-08-31"},
   "staatus": "avaldatud", "tekst": "terviktekst", "liik": "seadus", "valjaandja": "Riigikogu",
   "mitteJoustunud": false, "kehtivKehtetus": false,
   "muudetud": 1780383517668, "url": "/akt/120122024005.xml"}]}
```

What was measured:

| Query | Rows | Of the act itself |
|---|---|---|
| `lyhend=TuMS` | 107 | 107: the whole history, 1 June 2002 to 1 January 2027, contiguous |
| `lyhend=TuMS&kehtiv=2025-07-01` | 1 | 1 |
| `dokument=seadus&pealkiri=Tulumaksuseadus` | 330 | 107; the other 223 are planned versions that never took effect |
| `dokument=seadus&kehtiv=2025-01-01&pealkiri=tulumaksuseadus` | 201 | 1 (`120122024005`); 200 planned versions |
| `dokument=määrus&pealkiri=Töötasu alammäära kehtestamine` | 211 | 2; the rest are other years' regulations and municipal ones |
| the same with `valjaandja=Vabariigi Valitsus` | 28 | 2: the regulation's one text and the record of its repeal |

Four things about the rows drive the adapter:

- **`terviktekstID` is the act.** Every version of an act carries the same group number. A planned version that was replaced before it took effect has a group of its own and `mitteJoustunud: true`. Filtering on the group removes them all; the flag is checked as well.
- **`kehtivKehtetus: true` is not a text.** It is the record that the act stands repealed from `kehtivus.algus`. Its XML has an empty `<sisu/>`. It dates the end of the act's last text.
- **A title search is fuzzy.** «alammäära» also finds «alammäärade». It is only safe filtered on the group.
- **Dates are local ISO dates**, with `lopp` the last day in force (inclusive).

**XML** (one text):

```
https://www.riigiteataja.ee/public-api/api/v1/akt/{globaalID}/xml
```

Content type `application/octet-stream;charset=UTF-8`. The income tax act is 0,7 MB per version. An id that does not exist answers **HTTP 500** with a JSON error, not 404.

### C. The web application's own API ✔ verified, deliberately not used

Under the same `public-api` base the application calls, without a key:

| Route | Content |
|---|---|
| `/akt/{globaalID}` | metadata JSON (group, title, abbreviation, validity) |
| `/akt/{grupiId}/redaktsioonid` | the version list: ids and start dates only, in UTC (`2026-09-30T21:00:00Z` is 1 October) |
| `/akt/ajalugu/{grupiId}` | the history of every provision: 2,2 MB for the income tax act, 719 provisions |

`redaktsioonid` and the documented search were compared for the income tax act: **the same 107 ids and, once the UTC stamps are read in Estonian time, the same 107 start dates.**

The adapter uses the documented search and not `redaktsioonid`, for three reasons. The operator documents the search and announced its last change (the XML address) in the FAQ; the application's internal routes can change with any front-end release. The search gives closed validity ranges in local dates and the two flags; `redaktsioonid` gives start dates only, in UTC, and no way to tell a repeal record without a second call. And one request does it either way. The price is that a group number alone cannot be searched: a version list needs the act's abbreviation or its title, which the adapter reads from any of the act's texts or from `KNOWN_ACTS`.

`ajalugu` was used once, as a cross-check (§4). It is not a fetch source: it would mean rebuilding a paragraph from fragments.

### D. Bulk files ✘

`/avaandmed/ERT/` holds yearly zip files (43 GB for 2026). Not downloaded. A targeted ingest of 14 acts is some 200 requests.

### E. English translations ✘

RT publishes unofficial English translations per validity period (`/en/eli/530092025005/consolide`, the URLs the Country Report cites). They have no legal force and their ids (first digit 5) are not ids of Estonian texts. The adapter refuses these URLs with a hint. English text for retrieval comes from the project's own translation worker.

### F. robots.txt

`https://www.riigiteataja.ee/robots.txt` (144 kB) disallows, for every agent, the court-decision pages, three chronology pages and **5 647 individual acts**, one `Disallow: */akt/<id>/*` each. All 5 647 ids have 5 to 8 digits (the highest is 13310465): texts from before November 2010. The two routes the adapter uses are not disallowed, but the XML path of a listed act is (`…/akt/13310465/xml` matches `*/akt/13310465/*`). None of the anchor acts is listed. Because the scout hands the adapter ids it found on the web, the fetcher reads robots.txt once per process and refuses a disallowed URL before any request.

## 3. One real payload

Root `oigusakt`, in a namespace that depends on the kind of text: `tyviseadus_1_10.02.2010` (a law), `maarus_1_10.02.2010` (a regulation), `muutmisseadus_1_10.02.2010` (an amending act). The elements are the same; the parser drops the namespace.

```xml
<oigusakt xmlns="tyviseadus_1_10.02.2010">
  <metaandmed>
    <valjaandja>Riigikogu</valjaandja>
    <dokumentLiik>seadus</dokumentLiik>
    <tekstiliik>terviktekst</tekstiliik>
    <lyhend>TuMS</lyhend>
    <vastuvoetud>
      <aktikuupaev>1999-12-15</aktikuupaev>
      <avaldamismarge><RTosa>RT I</RTosa><RTaasta>1999</RTaasta><RTnr>101</RTnr><RTartikkel>903</RTartikkel>
        <aktViide>78069</aktViide></avaldamismarge>
      <joustumine>2000-01-01</joustumine>
    </vastuvoetud>
    <kehtivus>
      <kehtivuseAlgus>2026-10-01</kehtivuseAlgus>
      <kehtivuseLopp>2026-11-30+02:00</kehtivuseLopp>
    </kehtivus>
    <globaalID>109072026066</globaalID>
    <terviktekstiGrupiID>161969</terviktekstiGrupiID>
  </metaandmed>
  <aktinimi><nimi><pealkiri>Tulumaksuseadus</pealkiri></nimi></aktinimi>
  <muutmismarge>…</muutmismarge>            <!-- 177 of them: every amending act -->
  <sisu>
    <peatykk id="ptk1">
      <kuvatavNr><![CDATA[1. peatükk]]></kuvatavNr>
      <peatykkPealkiri>ÜLDSÄTTED</peatykkPealkiri>
      <paragrahv id="para4">
        <paragrahvNr>4</paragrahvNr>
        <kuvatavNr><![CDATA[§ 4. ]]></kuvatavNr>
        <paragrahvPealkiri>Maksumäärad</paragrahvPealkiri>
        <loige id="para4lg1">
          <loigeNr>1</loigeNr>
          <kuvatavNr><![CDATA[(1)]]></kuvatavNr>
          <sisuTekst>
            <tavatekst>Tulumaksu määr, välja arvatud lõigetes 2 ja 5 ning § 43 lõikes 4 nimetatud juhtudel, on 22%.</tavatekst>
          </sisuTekst>
          <muutmismarge>
            <avaldamismarge><RTosa>RT I</RTosa><avaldamineKuupaev>2023-06-30</avaldamineKuupaev>
              <RTartikkel>107</RTartikkel><aktViide>130062023107</aktViide></avaldamismarge>
            <joustumine>2025-01-01</joustumine>
          </muutmismarge>
        </loige>
        <loige id="para4lg1b1">
          <loigeNr ylaIndeks="1">1</loigeNr>
          <kuvatavNr><![CDATA[(1<sup>1</sup>)]]></kuvatavNr>
          …
```

| Element | Meaning | Maps to |
|---|---|---|
| `terviktekstiGrupiID` | the act: shared by all its versions | `instruments.national_id` = `tt-161969` |
| `globaalID` | this text | `instruments.metadata.globaal_id`, the snapshot URL |
| `paragrahv/@id` | the paragraph, stable across versions (`para4`, `para23b1` for § 23¹) | `legal_units.national_id` = `tt-161969/para4`, `path` = `para4` |
| `muutmismarge` | amendment note: publication and in-force date | the paragraph's `valid_from`; kept in the text |
| `kehtivus` | validity of this whole version | bounds which notes count; not a paragraph's validity |
| `vastuvoetud/joustumine` | the act's entry into force | start of a paragraph never amended |
| `peatykk`, `jagu`, `jaotis`, `osa` | chapter levels | `legal_units.metadata` (headings) |

Traps found in the payloads, each with a test in `tests/test_ee_parser.py`:

- **A superscript is a different paragraph.** «§ 20<sup>1</sup>» is § 20¹; flattened it reads § 201. Superscripts become their own characters (`20¹`), in the text and in citations (`TuMS § 23¹`). In `kuvatavNr` the markup sits inside CDATA.
- **Tables and formulas.** RT keeps what its schema has no element for as HTML inside `HTMLKonteiner` (the pension-age table of RPKS § 7; the numbered amendments of an amending act). Table rows are rendered one per line (`| 1953 | 63 a |`). A formula published as a picture (`<fail failNimi="RPKS_valem.png">`, base64 in the XML) is rendered `[pilt: RPKS_valem.png]`.
- **Folded runs.** «§ 14.–§ 19. [Kehtetud …]» is two `paragrahv` elements marked `kehtiv="0"`; the paragraphs between them are gone. The parser writes a repealed run out again, one stub per paragraph (also «§ 37¹.–§ 37⁷.»), so a paragraph held from an earlier version gets its repeal.
- **Provisions left out.** «[Käesolevast tekstist välja jäetud.]» folds the provisions that amend other acts. A new act's first versions print them in full (TöMS § 36–50, until the version of 22 June 2025). For an act in force since 2020 or later the run is written out as stubs that replace that text; for older acts it makes no unit.
- **Provisions printed ahead of their day.** RPKS § 7¹, enacted in 2019 for 1 January 2024, is printed in the texts of 2021 to 2023 with its future date. A paragraph whose dated notes all lie after the version's start is not loaded from that version; a subsection in that position is left out of the text.
- **Temporary provisions.** After its last day RT removes the text and adds «kehtis kuni 30.04.2022» to the note, whose in-force date does not change (the 2020 emergency excise rates, ATKEAS § 85¹⁶). The parser reads the expiry as a dated event.
- **Erratum notes** (`veaparandus`) come and go between versions of an unchanged text. They are left out.
- **Link targets** (`viideURI`) contain the id of the version they sit in. They are left out; the link's words are kept.

Rendered, § 4 reads as RT displays it:

```
§ 4. Maksumäärad
(1) Tulumaksu määr, välja arvatud lõigetes 2 ja 5 ning § 43 lõikes 4 nimetatud juhtudel, on 22%.
[RT I, 30.06.2023, 107 - jõust. 01.01.2025]
(1¹) Paragrahvi 1 lõigetes 2, 3, 4 ja 6‒8 nimetatud maksuobjekti puhul jagatakse maksustatav summa …
[RT I, 30.06.2023, 107 - jõust. 01.01.2025]
(3) [Kehtetu - RT I 2003, 88, 587 - jõust. 01.01.2005]
```

The amendment notes stay in the text. They are where RT says that a change applies retroactively («rakendatakse tagasiulatuvalt 2024. aasta 1. jaanuarist»), and they tell a reader which act set a value.

## 4. Point-in-time: from whole-act versions to one row per paragraph version

### The problem

The income tax act has 107 versions of 0,7 MB. Each holds all 104 paragraphs, of which a handful changed. Loading them all would store the same unchanged paragraph a hundred times.

### Sampling

Like the Dutch adapter, the Estonian one fetches only the versions in force at the EUROMOD policy dates (`POLICY_DATES`: **1 January and 1 July of 2022 to 2026**) and the version in force on the day of the fetch. For the income tax act that is 10 versions out of 107. For a repealed act the last text is always taken, and the repeal record gives its end. Unlike the Dutch adapter, it then fetches the few versions in between that a twice-amended paragraph needs (below): 5 more for the income tax act.

**A version that has not started is never taken.** RT publishes future versions as soon as their amending act is out (on 27 November 2026 the versions of 1 December 2026 and 1 January 2027 were already there). Such a version can be replaced before its day; the replaced ones are the `mitteJoustunud` rows. The parser may not read a clock, so the fetcher stamps the version list's reference with the day of the fetch (`horizon`), and the stamp is archived with the snapshot.

### A paragraph's own start date

Estonia's equivalent of the Dutch per-article `inwerking` is the `muutmismarge`. **A paragraph starts on the latest in-force date among the notes on it, on its subsections and on the chapters above it** (a chapter repealed or reworded as a whole is noted once, on the chapter). A paragraph never amended starts with the act. That date is the version identity:

```
source_version_id = tt-161969/para4@2025-01-01
valid_from        = 2025-01-01
valid_to          = NULL     (the loader closes it when the paragraph's next version arrives)
```

The same paragraph read from two sampled versions gives the same identity, so the loader holds one row. Notes dated after the version's start do not count.

### Proof on the income tax act

Ten sampled versions, 942 comparisons of a paragraph between two consecutive samples: **the text differs exactly when the derived start differs (93 times), and never otherwise (849 times)**. Every new start lies after the earlier sample's start and on or before the later one's.

§ 4 (the rate) in the database after the ingest:

| Validity | Rate in § 4 lõige 1 |
|---|---|
| `[2021-01-01, 2023-03-27)` | 20% |
| `[2023-03-27, 2025-01-01)` | 20% (lõige 2 changed) |
| `[2025-01-01, ∞)` | 22% |

Three versions, contiguous, no overlap. The provision history route (§2C) gives the same three change dates for § 4 in that period: lõige 2 on 1 January 2021 and 27 March 2023, lõiked 1, 1¹, 4 and 5 on 1 January 2025.

Across all 14 acts (126 sampled versions, 12 021 paragraph readings): 0 gaps and 0 overlaps in the database.

### What the notes do not say, and what the parser does about it

Replaying every archived version through the parser shows where one version identity carried two different texts:

| Case | Found | Handling |
|---|---|---|
| A word replaced throughout the act, noted once on the act («seaduses asendatud sõna „haigekassa” sõnaga „Tervisekassa”», 1 April 2023) | 55 paragraphs of RaKS | the act-level note dates every paragraph that holds the new word (matched on its stem, since it is declined) |
| A temporary provision emptied after its last day | ATKEAS § 85¹⁶ | «kehtis kuni» is read as a dated event |
| Erratum notes | RPKS § 12 | left out of the text |
| Provisions amending other acts, folded later | TöMS § 36–50 | stubs replace the text, on purpose |
| Not handled: a cross-reference corrected with only the note's wording changed; an editorial slip («2) )»); a heading added to a repealed stub; a word replaced with no act-level note | 6 identities in 12 021 readings (TLS § 109 and § 115, ATKEAS § 21 and § 66, RaKS § 64) | the later text replaces the earlier one under the same start |

### Between two sampled dates

Sampling is exact on the sampled dates. It can be wrong between them: a paragraph amended twice between two samples shows only its last state, and the loader would stretch the state before it up to that last change. Perehüvitiste seadus § 17 is the case. On 1 February 2023 the child allowance rose to 80 euros and its age limit to 19; on 1 July 2023 lõige 2 was reworded. Sampled on 1 January and 1 July 2023 only, the 60 euros and 16 years of 2022 stood as in force until 1 July 2023.

Of 889 paragraph changes between consecutive samples, 40 were of this kind. The notes of the later sample give the first change away (§ 17 lõige 3 still says «jõust. 01.02.2023»). So:

1. the version list tells each sampled version which versions were passed over since the previous sample (`since`, `between`);
2. the version's parser asks for the one in force on each such day (`doc.metadata["child_refs"]`), and tells it when the paragraph's version in it ended (`until`);
3. that version gives the paragraphs it was asked for and no other, and the loader places them between the two it holds.

After the ingest § 17 reads 60 euros and 16 years until 1 February 2023, 80 euros and 19 years from then, and the reworded lõige 2 from 1 July 2023. Across the 14 acts this added 25 versions to the 126 sampled (5 to the income tax act's 10), and each of the 40 double changes is now a version start in the database.

Why a version in between gives only the paragraphs asked for: it is loaded after the sampled ones. Any other paragraph of it shares its version identity with a later text, and loading it would put the older text's snapshot, and in the six cases of the table above its older words, on that version.

**Not seen by this:** a subsection amended twice between two samples, whose note names the second change only. The first state is then missing between the two dates, and the state before it is held too long. It can be repaired by ingesting the version in between by hand: `cli instrument ee tt-<group>/<globaalID>`.

### Acts with no entry-into-force date

Three anchor acts (KMS, RaKS, PISTS) state no `joustumine` for the act: it "enters into force pursuant to § 50". A paragraph of theirs that was never amended starts on the day the act was adopted, recorded as `amendment_note.start_basis = "act_adoption"`. That is some months too early, in 2002 to 2004, far outside the EUROMOD window. The day is a constant, never the start of the version being read.

## 5. Identifier scheme

| Id | Example | What it is |
|---|---|---|
| `globaalID` | `109072026066` | one published text. 12 digits since November 2010: gazette part (1 = RT I … 4 = RT IV, local government), day, month, year, item (`1 09 07 2026 066` = RT I, 09.07.2026, 66). 5 to 8 digits for texts migrated from before. This is the number in a `riigiteataja.ee/akt/<id>` URL. |
| group | `161969` | `terviktekstiGrupiID` / `terviktekstID`: all the consolidated texts of one act. Not shown in any URL. |
| abbreviation | `TuMS` | RT's own `lyhend`; laws have one, regulations do not. |

**A group number and a `globaalID` are different number spaces that collide.** `/akt/161969` is a municipal regulation of Vasalemma; group 161969 is the income tax act. Hence the prefix: the act is `tt-161969` everywhere in this system (tt for terviktekst).

Source ids the adapter accepts:

| `cli instrument ee …` | Fetches | Loads |
|---|---|---|
| `109072026066` (any text of an act) | that text's XML, then the act's version list, then the sampled versions | the act, as `tt-161969` |
| `tt-161969` | the version list of a known act (`KNOWN_ACTS`) | the same |
| `tt-161969/120122024005` | one version | that version's paragraphs |
| `130062023107` (a text with no group: an amending act) | that text | the act as published, as `130062023107`, `metadata.as_published` |

Whichever of an act's hundred texts a URL names, the same sampled versions are ingested. A bare id is only read for the act it belongs to.

Citations: `TuMS § 4`, `RPKS § 7¹` for a law; `Vabariigi Valitsuse 19.12.2024 määrus nr 87 § 1` for a regulation (issuer in the genitive, date, number: every year's minimum wage regulation has the same title, the citation tells them apart); the act's title for a law with no abbreviation. A regulation's legal basis is its own unit (`… preambul`).

## 6. Design: resolve and fetch

**Resolve** — a citation (`TuMS § 4`, or the full title) is matched against `KNOWN_ACTS` and gives the act's version list; the version in force on the citation's date is taken with the sampled ones. An act outside the table is ingested by the number of any of its texts; RT's search is by title, and a title is not an identity.

**Fetch** — four generations, each archived before it is parsed:

1. the text named (`…/akt/{id}/xml`): which act is this;
2. the version list (`…/otsi?lyhend=…`, or by title, kind and issuer for a regulation), filtered on the group; further pages if a title search runs long (`tt-161969/leht-2`), the act's rows travelling with the reference;
3. the sampled versions, oldest first;
4. the versions in between that a twice-amended paragraph needs.

**Politeness** is in `fetcher.py`: one request at a time, at least 0,6 s apart; three attempts on 429 and 5xx; robots.txt read once per process and obeyed. The income tax act is 18 requests: robots.txt, the text named, the version list, 10 sampled versions and 5 in between.

**Nothing in the parser raises on a payload it cannot use.** `cli reparse` replays every archived snapshot, failed attempts included (a 500, the HTML shell). The parser states the problem in `doc.metadata["problem"]`, and the adapter's `expand`, which only a live ingest calls, turns it into an error.

```sh
cd Nomotheca-RAG/ingest
export EUROMOD_DATABASE_URL=postgresql://jrc:jrc@localhost:5434/legislation
# The 14 anchor acts, by the text in force on 27 November 2026 (TTTS by its repeal record)
for id in 109072026066 116102026014 130062026040 116102026006 111072026059 130062026065 111072026061 \
          130062026038 107032023052 130062026020 130062026028 103072026035 130062026129 103072026013; do
  uv run python -m nomotheca_ingest.cli instrument ee "$id" | tail -2
done
# The Government's minimum wage regulations, 2022 to 2026
for id in 111122021017 113122022033 109122023005 121122024026 124032026005; do
  uv run python -m nomotheca_ingest.cli instrument ee "$id" | tail -2
done
uv run python -m nomotheca_ingest.cli canary ee
```

## 7. Freshness canary

One fact per system year, each a change the Country Report (Y16, §2.2 "Main policy changes") names. `canary_facts()` in `countries/ee/resolver.py`:

| Year | Citation | Latest version must start on or after | Fact |
|---|---|---|---|
| 2022 | Vabariigi Valitsuse 09.12.2021 määrus nr 116 § 1 | 2022-01-01 | minimum wage 654 euros |
| 2023 | Vabariigi Valitsuse 09.12.2022 määrus nr 124 § 1 | 2023-01-01 | minimum wage 725 euros |
| 2023 | PHS § 17 | 2023-02-01 | child allowance 60 → 80 euros, age limit 16 → 19 |
| 2024 | PHS § 21 | 2024-01-01 | large-family allowance 650 / 850 → 450 / 650 euros |
| 2025 | TuMS § 4 | 2025-01-01 | income tax rate 20% → 22% |
| 2026 | TuMS § 23 | 2026-01-01 | basic allowance: a flat 8 400 euros a year |

The 2025 fact is the "art. 197 equivalent": `TuMS § 4` at 1 June 2025 must read «on 22%», and at 1 June 2024 «on 20%».

## 8. Status (27 November 2026)

Ingested into the local database with the commands of §6: 19 instruments, **1 389 units, 2 286 dated versions, 2 490 chunks**, from 189 archived responses (72 MB, all HTTP 200) in 19 fetch runs.

| Act | `national_id` | Versions RT holds | Sampled | In between | Units | Dated versions |
|---|---|---|---|---|---|---|
| TuMS — income tax | `tt-161969` | 107 | 10 | 5 | 104 | 208 |
| SMS — social tax | `tt-161985` | 60 | 10 | 2 | 18 | 47 |
| TKindlS — unemployment insurance | `tt-162491` | 55 | 9 | 1 | 73 | 120 |
| KoPS — funded pensions | `tt-157541` | 49 | 8 | 0 | 109 | 138 |
| PHS — family benefits | `tt-1035395` | 28 | 9 | 3 | 84 | 175 |
| SHS — social welfare | `tt-1032355` | 47 | 10 | 7 | 230 | 403 |
| RPKS — state pensions | `tt-153716` | 65 | 10 | 0 | 112 | 164 |
| TöMS — labour market measures | `tt-1056097` | 8 | 5 | 1 | 52 | 77 |
| TTTS — labour market services (repealed 1 January 2024) | `tt-159033` | 60 | 3 | 0 | 70 | 75 |
| PISTS — disability benefits | `tt-159387` | 44 | 8 | 1 | 42 | 65 |
| RaKS — health insurance | `tt-162949` | 86 | 11 | 3 | 97 | 242 |
| TLS — employment contracts | `tt-331584` | 45 | 9 | 1 | 162 | 233 |
| KMS — VAT | `tt-163383` | 61 | 8 | 0 | 56 | 91 |
| ATKEAS — excises | `tt-163125` | 81 | 11 | 1 | 160 | 228 |
| Minimum wage 2022 (VV 09.12.2021 nr 116) | `tt-1053035` | 1 | 1 | 0 | 4 | 4 |
| Minimum wage 2023 (VV 09.12.2022 nr 124) | `tt-1055325` | 1 | 1 | 0 | 4 | 4 |
| Minimum wage 2024 (VV 08.12.2023 nr 113) | `tt-1057908` | 1 | 1 | 0 | 4 | 4 |
| Minimum wage 2025 (VV 19.12.2024 nr 87) | `tt-1060164` | 1 | 1 | 0 | 4 | 4 |
| Minimum wage from 1 April 2026 (VV 23.03.2026 nr 36) | `tt-1063142` | 1 | 1 | 0 | 4 | 4 |

Checks run on the result:

- **No gap, no overlap**: over all 1 389 units, every version ends where the next begins.
- **Every act still in force has exactly one open version per unit**, and it comes from the act's newest text: no paragraph that vanished from a later text is left standing. The repealed acts (TTTS, four minimum wage regulations) have none.
- **No version starts after the day of the ingest.**
- 9 pairs of consecutive versions have the same text. Eight come from a note on the chapter or division above that did not change the paragraph's own words (RaKS § 41–49 on 1 January 2025, TöMS § 16), one from a court ruling printed ahead of its day (TKindlS § 9). A boundary too many, never an overlap.
- **Point in time** (`validity @> date`):

| Query | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| `TuMS § 4`, rate, on 1 June | 20% | 20% | 20% | **22%** | 22% |
| `TuMS § 23`, basic allowance, on 1 July | 6000 | 7848 | 7848 | 7848 | 8400 |
| `PHS § 17`, child allowance, on 1 July | 60 | 80 | 80 | 80 | 80 |
| `PHS § 21`, 3 to 6 children, on 1 July | 300 | 650 | 450 | 450 | 450 |
| minimum wage regulation in force on 1 July, § 1 | 654 | 725 | 820 | 886 | 946 |

  and between the sampled dates: `PHS § 17` on 15 January 2023 reads 60 euros, on 1 March 2023 80 euros.
- **`chunks.context_header`**: `Tulumaksuseadus > TuMS § 4 (vig. 2025-01-01)`, `Töötasu alammäära kehtestamine > Vabariigi Valitsuse 19.12.2024 määrus nr 87 § 1 (vig. 2025-01-01)`, `Riikliku pensionikindlustuse seadus > RPKS § 7 (vig. 2022-06-01)`. All 2 490 have the form; the longest chunk is 5 999 characters.
- **Canaries**: `cli canary ee` reports the six facts of §7 `ok`.
- **A citation resolves**: `cli citation ee "SMS § 2" 2025-06-01` went through the resolver to the Social Tax Act's version list, read 12 texts and left the act as it was (18 units, 47 versions).
- **Archive replay**: `cli reparse EE` reads all 189 snapshots and rebuilds the same corpus without a request. It was used that way during development, including over the snapshots of a run that had failed.
- **Tests**: `tests/test_ee_parser.py` and `tests/test_ee_fetcher.py`, inline excerpts of the payloads above, no network and no database.

## 9. Open points

1. **The annual State Budget Act is not ingested.** The Country Report names it for the social tax minimum base and the pensioner's living alone allowance; the subsistence level, the unemployment allowance rate and the base rates of family benefits are likely there too, which was not checked. Each year's act is its own instrument with no abbreviation («2025. aasta riigieelarve seadus»); the adapter takes it by the number of its text like any other act. Not tried: its size and its tables.
2. **Annexes are files.** A regulation's annex is a PDF or image under `/aktilisa/…`, not part of the XML. Not read. A reviewer can upload one as a contributed document; pasting its URL is refused, since the router takes every riigiteataja.ee URL for the portal's.
3. **Not looked for:** where the yearly pension index and the amounts indexed on 1 April are published, and the act that sets the unemployment insurance contribution rates. The Country Report cites neither by name.
4. **A subsection amended twice between two sampled dates** is seen in its last state only (§4). Ingesting every version of the window instead of sampling would remove the case, at about three times the requests.
5. **A never-amended paragraph with one announced subsection** has the same shape as a paragraph printed ahead of its day, and is not loaded until the subsection is in force (RPKS § 68 was not held for 2022 and 2023).
6. **An act renamed** would be searched under its new title only. Laws are searched by abbreviation, which does not change; a regulation renamed inside the window would lose its older versions.
7. **robots.txt is not archived.** It is read with a plain request, once per process. The snapshot archive holds source documents only.
8. **Licence.** None was found on the site (see the survey). The FAQ's statement on open data was taken from the survey, not re-read.
9. **Embeddings and translation** have not been run for Estonian. `fts_et` is `simple` + unaccent: PostgreSQL has no Estonian stemmer, so the lexical leg matches exact word forms only, in a language with fourteen cases.
