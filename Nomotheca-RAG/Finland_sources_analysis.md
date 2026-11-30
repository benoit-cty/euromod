# Harvesting Legislation — Source Strategy (FI)

*Companion to [`11_database-model.md`](11_database-model.md), [`12_ingestion-architecture.md`](12_ingestion-architecture.md), [`Netherlands_sources_analysis.md`](Netherlands_sources_analysis.md) (the adapter this most closely follows: whole-act XML per version, sampled at policy dates) and [`Lithuania_sources_analysis.md`](Lithuania_sources_analysis.md) (the template). Question: where does the FI fetch skill get legal text from, and what does a Finlex "version" mean in time? Every finding below was verified hands-on on 2026-11-27 against the live API, unless it says otherwise. The adapter is `ingest/src/nomotheca_ingest/countries/fi/`.*

---

## 1. Framing: what we actually need to ingest

Finland has one official source, good XML, and no key. The fetch problem is solved in an afternoon. The hard part is time: **a Finlex consolidated version is not the law on a day**, and reading it as if it were loads wrong values with correct-looking dates (§2C).

Fiscal parameters move through four channels:

1. **Amendments to the substantive acts.** Allowances, credits and most benefit amounts are *in* the acts and are rewritten every December: the basic allowance in Tuloverolaki 106 §, the work income credit in 125 §, the child benefit amounts in Lapsilisälaki 7 §.
2. **Yearly acts.** The state income tax scale is not in Tuloverolaki. 124 § says the scale «säädetään erikseen» (is enacted separately), and each year has its own act: «Laki vuoden 2025 tuloveroasteikosta» (701/2024). The health insurance contribution rates are likewise a yearly act or decree.
3. **Yearly decrees.** The employee's earnings-related pension contribution (7,15 % and 8,65 % in 2025), the pension index and the wage coefficient are ministerial decrees; the health insurance contribution rates were a Government decree for 2022 to 2024 and 2026, and an act for 2025.
4. **Index-linked amounts that no statute prints.** Kansaneläkelaki, Työttömyysturvalaki and the other benefit acts state amounts at a base index level; the euro amounts of a year come from the national pension index (KEL index) and are published by Kela. See §2G and the open points.

The anchor acts, with the id used everywhere in this adapter (`<year>/<number>`, the form of every Finlex URL; a Finn cites the same act number first, «1535/1992»). Units and versions are what the local database held on 2026-11-27 after the ingest of §7:

| Finlex id | Title | Kind | Units | Versions | Texts fetched | Covers |
|---|---|---|---|---|---|---|
| `1992/796` | Lapsilisälaki | laki | 32 | 41 | 6 | child benefit amounts (7 §) |
| `1992/1535` | Tuloverolaki | laki | 236 | 347 | 10 | income tax: allowances (100, 105, 106 §), capital income rates and pension surtax (124 §), work income credit (125 §) |
| `1993/477` | Äitiysavustuslaki | laki | 30 | 36 | 5 | maternity grant |
| `1994/65` | Opintotukilaki | laki | 101 | 123 | 6 | study grant |
| `1996/1128` | Laki lasten kotihoidon ja yksityisen hoidon tuesta | laki | 46 | 62 | 5 | child home care allowance |
| `1997/1412` | Laki toimeentulotuesta | laki | 64 | 127 | 8 | social assistance |
| `1998/555` | Laki työttömyysetuuksien rahoituksesta | laki | 78 | 137 | 8 | unemployment insurance contributions (18 §) |
| `2001/456` | Laki kansaneläkeindeksistä | laki | 6 | 6 | 1 | the national pension (KEL) index rule |
| `2002/1290` | Työttömyysturvalaki | laki | 200 | 407 | 10 | unemployment allowances, labour market subsidy |
| `2004/1224` | Sairausvakuutuslaki | laki | 279 | 415 | 11 | sickness, pregnancy and parental allowances; health insurance contributions (18 luku) |
| `2006/395` | Työntekijän eläkelaki | laki | 245 | 288 | 8 | employee pension insurance (TyEL) |
| `2006/1272` | Yrittäjän eläkelaki | laki | 185 | 209 | 6 | self-employed pension insurance |
| `2006/1280` | Maatalousyrittäjän eläkelaki | laki | 204 | 233 | 6 | farmers' pension insurance |
| `2007/568` | Kansaneläkelaki | laki | 118 | 141 | 7 | national pension |
| `2007/571` | Laki eläkkeensaajan asumistuesta | laki | 64 | 79 | 7 | housing allowance for pensioners |
| `2010/703` | Laki takuueläkkeestä | laki | 41 | 47 | 5 | guarantee pension |
| `2012/484` | Laki yleisradioverosta | laki | 6 | 7 | 2 | public broadcasting (Yle) tax |
| `2014/938` | Laki yleisestä asumistuesta | laki | 57 | 86 | 6 | general housing allowance |
| `2016/771` | Laki työnantajan sairausvakuutusmaksusta | laki | 11 | 11 | 1 | employer's health insurance contribution |
| `2021/620` | Laki vuoden 2023 tuloveroasteikosta | laki | 0 | 0 | 1 | **never in force** (repealed by 1122/2022 before 1.1.2023): recorded, no units |
| `2021/937` | Sosiaali- ja terveysministeriön asetus työntekijän työeläkevakuutusmaksuprosenteista vuonna 2022 | ministerion_asetus | 2 | 2 | 1 | employee's pension contribution 2022 (as enacted) |
| `2021/938` | Sosiaali- ja terveysministeriön asetus yrittäjän työeläkevakuutusmaksuprosenteista ja maatalousyrittäjän työeläkevakuutusmaksun perusprosenteista vuonna 2022 | ministerion_asetus | 2 | 2 | 1 | self-employed and farmers' pension contribution 2022 (as enacted) |
| `2021/1016` | Valtioneuvoston asetus sairausvakuutusmaksujen maksuprosenteista vuonna 2022 | valtioneuvoston_asetus | 4 | 4 | 1 | health insurance contribution rates 2022 (text read as enacted: `2021/1016/alkup`) |
| `2021/1131` | Laki vuoden 2022 tuloveroasteikosta | laki | 2 | 2 | 1 | state income tax scale 2022 |
| `2022/882` | Sosiaali- ja terveysministeriön asetus yrittäjän työeläkevakuutusmaksuprosenteista ja maatalousyrittäjän työeläkevakuutusmaksun perusprosenteista vuonna 2023 | ministerion_asetus | 2 | 2 | 1 | self-employed and farmers' pension contribution 2023 |
| `2022/903` | Sosiaali- ja terveysministeriön asetus työntekijän työeläkevakuutusmaksuprosenteista vuonna 2023 | ministerion_asetus | 2 | 2 | 1 | employee's pension contribution 2023 |
| `2022/921` | Valtioneuvoston asetus sairausvakuutusmaksujen maksuprosenteista vuonna 2023 | valtioneuvoston_asetus | 4 | 4 | 1 | health insurance contribution rates 2023 |
| `2022/1122` | Laki vuoden 2023 tuloveroasteikosta | laki | 2 | 2 | 1 | state income tax scale 2023 |
| `2023/1008` | Sosiaali- ja terveysministeriön asetus työntekijän työeläkevakuutusmaksuprosenteista vuonna 2024 | ministerion_asetus | 2 | 2 | 1 | employee's pension contribution 2024 |
| `2023/1009` | Sosiaali- ja terveysministeriön asetus yrittäjän työeläkevakuutusmaksuprosenteista ja maatalousyrittäjän työeläkevakuutusmaksun perusprosenteista vuonna 2024 | ministerion_asetus | 2 | 2 | 1 | self-employed and farmers' pension contribution 2024 |
| `2023/1026` | Valtioneuvoston asetus sairausvakuutusmaksujen maksuprosenteista vuonna 2024 | valtioneuvoston_asetus | 4 | 4 | 1 | health insurance contribution rates 2024 |
| `2023/1193` | Laki vuoden 2024 tuloveroasteikosta | laki | 2 | 2 | 1 | state income tax scale 2024 |
| `2023/1296` | Laki eräiden kansaneläkeindeksiin ja elinkustannusindeksiin sidottujen etuuksien ja rahamäärien indeksitarkistuksista vuosina 2024–2027 | laki | 2 | 3 | 2 | freeze of KEL-index-linked amounts 2024–2027 |
| `2024/573` | Sosiaali- ja terveysministeriön asetus palkkakertoimesta vuodelle 2025 | ministerion_asetus | 2 | 2 | 1 | wage coefficient 2025 |
| `2024/574` | Sosiaali- ja terveysministeriön asetus työeläkeindeksistä vuodelle 2025 | ministerion_asetus | 2 | 2 | 1 | earnings-related pension index 2025 |
| `2024/621` | Sosiaali- ja terveysministeriön asetus työntekijän työeläkevakuutusmaksuprosenteista vuonna 2025 | ministerion_asetus | 2 | 2 | 1 | employee's pension contribution 2025 (7,15 % / 8,65 %) |
| `2024/622` | Sosiaali- ja terveysministeriön asetus yrittäjän työeläkevakuutusmaksuprosenteista ja maatalousyrittäjän työeläkevakuutusmaksun perusprosenteista vuonna 2025 | ministerion_asetus | 2 | 2 | 1 | self-employed and farmers' pension contribution 2025 |
| `2024/694` | Laki sairausvakuutusmaksujen maksuprosenteista vuonna 2025 | laki | 4 | 4 | 1 | health insurance contribution rates 2025 (an act that year) |
| `2024/701` | Laki vuoden 2025 tuloveroasteikosta | laki | 2 | 2 | 1 | state income tax scale 2025 |
| `2025/1026` | Valtioneuvoston asetus sairausvakuutusmaksujen maksuprosenteista vuonna 2026 | valtioneuvoston_asetus | 4 | 4 | 1 | health insurance contribution rates 2026 |
| `2025/1140` | Laki vuoden 2026 tuloveroasteikosta | laki | 2 | 2 | 1 | state income tax scale 2026 |

«Texts fetched» is the number of consolidated versions read for the act (1 for an act with no versions, or read as enacted). Total: 41 instruments, 2 055 units, 2 855 versions, 2 894 chunks, from 254 archived responses (58 MB).

Three identifier facts:

- **`<year>/<number>` is the stable key**: it is in the portal URL (`finlex.fi/fi/lainsaadanto/1992/1535`), the ELI (`http://data.finlex.fi/eli/sd/1992/1535/ajantasa`), the Akoma Ntoso path (`/akn/fi/act/statute-consolidated/1992/1535`) and `instruments.national_id`. The citation form «1535/1992» is kept in `instruments.metadata.saadosnumero`.
- **A consolidated version is named after a statute**: `fin@20240702` is the text with everything up to statute 702/2024 written in. The same eight digits are the suffix of an element's `eId` (`…sec_106v20240702`: this wording comes from 702/2024).
- **Statute numbers before 1900 or of the form `39-001`** (Rikoslaki is `1889/39-001`) are not accepted by the adapter. No fiscal act needs them.

## 2. Candidate sources, evaluated

### A. finlex.fi portal (HTML) ✘ not the fetch source

The human-facing site of the Ministry of Justice, maintained by the Legal Register Centre. It is never fetched: the open-data API serves the same texts as XML. Its URLs are the canonical citation recorded in provenance (`instruments.metadata.finlex_url`) and what a reviewer pastes or the scout finds:

| URL | What it is |
|---|---|
| `https://www.finlex.fi/fi/lainsaadanto/1992/1535` | consolidated text («ajantasainen lainsäädäntö»); `/sv/lagstiftning/…` and `/en/legislation/…` in Swedish and English |
| `https://www.finlex.fi/fi/lainsaadanto/saadoskokoelma/2024/702` | the statute as enacted (Statute Book); `/sv/lagstiftning/forfattningssamling/…`, `/en/legislation/collection/…` |
| `https://www.finlex.fi/fi/laki/ajantasa/1992/19921535` | the pre-2025 URL; answers 308 to the first form |

The same site numbers its case law and government proposals `<year>/<number>` too (`/fi/hallituksen-esitykset/2024/108`, `/fi/oikeuskaytanto/…/2024/12`), so the adapter's `UrlSource.id_pattern` requires a statute path segment before the id (§3).

### B. **Finlex open data REST API** ✔ the fetch source

```
https://opendata.finlex.fi/finlex/avoindata/v1
```

Keyless. OpenAPI description: `https://opendata.finlex.fi/Finlex_avoin_data_v0_4_0.yaml`; guide: `https://www.finlex.fi/en/open-data/integration-quick-guide`. The endpoints the adapter uses:

| Request | Answer |
|---|---|
| `GET /akn/fi/act/statute-consolidated/{year}/{nr}/fin@latest` | the newest consolidated text, Akoma Ntoso 3.0 XML (the guide notes a 10-minute cache on `@latest`) |
| `GET /akn/fi/act/statute-consolidated/{year}/{nr}/fin@{version}` | one consolidated version. `fin@` with nothing after it is the act's first text where Finlex serves one: the only text of an act never amended (701/2024), the first of an act amended since (1296/2023 has `fin@` and `fin@20260054`). It answers 404 for Tuloverolaki, whose served versions begin at `fin@20150299` |
| `GET /akn/fi/act/statute/{year}/{nr}/fin@` | the statute as enacted |
| `GET /akn/fi/act/statute-consolidated/list?format=json&startYear={y}&endYear={y}&documentNumber={nr}&limit=10[&lastSeen={akn path}]` | a JSON array of `{"akn_uri": "…/1992/1535/fin@20150299", "status": "MODIFIED"}`: the versions of one act, Finnish then Swedish |

Observed behaviour:

- **Paging is keyset since 17 November 2026.** A list page holds at most 10 rows; the next one is asked for with `lastSeen=` the AKN path of the last row (`/akn/fi/act/statute-consolidated/1992/1535/fin@20161532`). The `page` parameter was removed that day (the Finnish open-data page announces it as a breaking change). Rows are ordered by URI, so `fin@…` rows all come before `swe@…`: the fetcher stops at the first page that reaches the Swedish versions (10 pages for Tuloverolaki instead of 18).
- **`content-encoding: gzip` is sent whether or not the client asks for it.** httpx inflates it; plain curl without `--compressed` writes the compressed bytes. `akn.decode` inflates a body that starts with the gzip magic, so a snapshot archived either way parses.
- **A User-Agent header is documented as required.** Not tested without one from this network (the proxy refuses such requests itself). The ingester sends `nomotheca-legislation-ingest/0.1`.
- **429 «Too Many Requests» is documented**, with no rate named. None was seen in roughly 500 requests over the day, never more than one every 0,6 seconds. The fetcher spaces requests by 0,6 s and uses the shared retry loop (429 and 5xx, exponential back-off, five attempts).
- **404** for an unknown statute or version, with an empty body.
- **Size**: Tuloverolaki is 1,2 MB of XML per version (about 135 kB compressed).
- **Titles may contain a carriage return** (`työntekijän &#13;työeläkevakuutusmaksuprosenteista`); whitespace is collapsed.

**Licence and legal status.** The Finlex FAQ (`https://www.finlex.fi/en/faq`) states: «Finlex open data is available under a Creative Commons Attribution 4.0 (CC BY 4.0) licence» and «There are no restrictions on use, on the right of access to information or on the utilisation of the data published in Finlex.» Consolidated texts are informational: every one carries `<FRBRauthoritative value="false"/>`, the statute as enacted `true`. The authentic languages are Finnish and Swedish.

**One real payload** (Tuloverolaki, `fin@20260873`, trimmed):

```xml
<akomaNtoso xmlns="http://docs.oasis-open.org/legaldocml/ns/akn/3.0" xmlns:finlex="http://data.finlex.fi/schema/finlex">
 <act contains="multipleVersions" name="main">
  <meta>
   <identification source="#organization_fi.finlex">
    <FRBRWork>
     <FRBRuri value="/akn/fi/act/statute-consolidated/1992/1535"/>
     <FRBRalias name="eli" value="http://data.finlex.fi/eli/sd/1992/1535/ajantasa"/>
     <FRBRdate date="1992-12-30" name="dateIssued"/>
     <FRBRauthoritative value="false"/>
    </FRBRWork>
    <FRBRExpression>
     <FRBRuri value="/akn/fi/act/statute-consolidated/1992/1535/fin@20260873"/>
     <FRBRalias name="eli" value="http://data.finlex.fi/eli/sd/1992/1535/ajantasa/2026-10-09/fin"/>
     <FRBRdate date="2026-10-09" name="dateConsolidated"/>
     <FRBRversionNumber value="20260873"/>
    </FRBRExpression>
   </identification>
   <proprietary source="#organization_fi.finlex">
    <finlex:typeStatute refersTo="#act"/>
    <finlex:isInForce value="true"/>
    <finlex:inForce><finlex:dateEntryIntoForce date="1993-01-01"/></finlex:inForce>
    <finlex:amendedBy>                                   <!-- 243 statutes -->
     <finlex:statuteReference>
      <finlex:ref href="/akn/fi/act/statute/2024/702">702/2024</finlex:ref>
      <finlex:inForce><finlex:dateEntryIntoForce date="2025-01-01">1.1.2025</finlex:dateEntryIntoForce></finlex:inForce>
     </finlex:statuteReference>
     …
    </finlex:amendedBy>
   </proprietary>
  </meta>
  <preface><p><docNumber>1535/1992</docNumber><docTitle>Tuloverolaki</docTitle></p></preface>
  <body>
   <hcontainer name="statuteProvisionsWrapper">
    <part eId="part_3"><num>III OSA</num> …
     <chapter eId="part_3__chp_5"><num>5 luku</num> …
      <section eId="part_3__chp_5__sec_106v20251141" finlex:originalVersion="@20251141"
               finlex:originalVersionLabel="5.12.2025/1141">
       <num>106 §</num><heading …>Perusvähennys</heading>
       <subsection eId="…sec_106v20251141__subsec_1v20251141"><content>
        <p>Jos verovelvollisen luonnollisen henkilön puhdas ansiotulo … ei ole 4 265 euron määrää suurempi, …</p>
       </content></subsection>
      </section>
      <hcontainer eId="note_66" name="noteAuthorial"><content>
       <p>L:lla <ref href="/akn/fi/act/statute/2025/1141">1141/2025</ref> muutettu 106 § tuli voimaan 1.1.2026.
          Aiempi sanamuoto kuuluu:</p></content></hcontainer>
      <section eId="part_3__chp_5__sec_106v20240702" …>        <!-- the wording it replaced: 4 115 -->
      <hcontainer eId="note_67" name="noteAuthorial"> … muutettu 106 § tuli voimaan 1.1.2025. Aiempi sanamuoto kuuluu: …
      <section eId="part_3__chp_5__sec_106v20231194" …>        <!-- and the one before: 3 980 -->
   …
   <hcontainer name="amendmentEntryIntoForceAndApplianceProvisions">
    <hcontainer eId="entryIntoForce_20240702" name="entryIntoForce">
     <heading>5.12.2024/702:</heading>
     <content><p>Tämä laki tulee voimaan 1 päivänä tammikuuta 2025. Lain 53 c § tulee voimaan 1 päivänä tammikuuta 2026. …</p>
      <p>Lakia sovelletaan ensimmäisen kerran vuodelta 2025 toimitettavassa verotuksessa. …</p></content>
    </hcontainer>
    …                                                    <!-- one block per amending statute -->
```

### C. What a version is in time ⚠️ **the findings that shape the adapter**

**C1. A version has no validity date; it is minted when a statute is published.** Tuloverolaki has 89 Finnish versions, `fin@20150299` to `fin@20260873`, exactly one per amending statute since 2015 (checked: every version id is in the newest version's `amendedBy` table and every statute of 2015 or later in that table has a version). The three dates a version carries are none of them a validity:

| Field | Tuloverolaki `fin@20240702` | What it is |
|---|---|---|
| date in the expression's ELI alias, `…/ajantasa/2024-12-05/fin` | 2024-12-05 | the day statute 702/2024 was **issued** (its label is «5.12.2024/702»). The statute took effect on 1 January 2025. |
| `dateConsolidated` | 2026-10-09 | the day Finlex last **rebuilt** the file. Every version of the act shows the same date. |
| `FRBRversionNumber` | 20240702 | normally the version id; it can lag: Sairausvakuutuslaki `fin@20260985` was served with `FRBRversionNumber` 20260703 and the alias date of 703/2026. The adapter reads the version from the URI and its date from the heading of that statute's commencement clause. |

So the mapping asked for is: **version → the statute it is named after → that statute's entry into force**, which the `finlex:amendedBy` table of the newest version gives for all of them (one request). "The version current on date D" is the highest-numbered version whose statute was in force by D (`versions.select_versions`). It holds every amendment in force on D, and often later ones already published.

**C2. A version prints several wordings of one provision.** New wording first, then an editors' note saying when it starts, then the wording it replaces — which is the one in force until that day (payload above). Tuloverolaki 124 § in `fin@20260873` states the tax rate of a partly exempt entity three times: 4,66 (from 1.6.2026), 4,67 (from 1.1.2025), 4,68. Parsed as one text the section has three rates. `wordings.py` therefore treats each amendable element as a *slot* (named from the `eId` without its `v<statute>` suffix; a section from its printed number, see C7) holding dated *wordings*, and a section's text on a date takes each slot in the wording of that day.

The editors' notes, by frequency in 17 acts: «L:lla 393/2026 muutettu 3 momentti tuli voimaan 1.6.2026. Aiempi sanamuoto kuuluu:» (also «tulee voimaan», and with the verb left out); «L:lla 390/2025 lisätty 9 a § on väliaikaisesti voimassa 1.1.2026–31.12.2026.»; «1 momentti on L:lla 873/2026 väliaikaisesti muutetussa muodossaan voimassa 13.10.2026–31.12.2026. Aiempi sanamuoto kuuluu:»; «… tuli voimaan 1.6.2026 ja on voimassa väliaikaisesti 31.12.2029 saakka …». A note may quote the earlier wording in its own text instead of printing it as an element. Notes about something else («OsakeyhtiöL 734/1978 on kumottu L:lla 624/2006, ks. …») date nothing and are kept in the unit text as `[Finlex: …]`.

**C3. The `amendedBy` table has one date per statute, and a statute can start its provisions on different days.** Statute 619/2021 is tabled «1.7.2021»; its tax changes (30, 96, 97, 100, 105, 106, 108 … §) took effect on 1 January 2023. Statute 702/2024 is tabled «1.1.2025»; its 53 c § starts on 1 January 2026. The provision's own date is in the editors' note printed after it, and only while Finlex keeps the note (roughly the tax year concerned and the next). Order of trust for a wording's first day: the note; the table; the statute's own commencement clause; its date of issue.

**C4. Placeholders.** A repealed provision stays as a sentence: «105 a § on kumottu L:lla 5.12.2024/702, joka tuli voimaan 1.1.2025. Aiempi sanamuoto kuuluu:». The same repeal reads «… ja tulee voimaan 1.1.2023. Aiempi sanamuoto kuuluu:» in a version made before the day and «104 § on kumottu L:lla 29.6.2021/619.» in one made later. A lapsed temporary provision becomes «58 b § oli väliaikaisesti voimassa 1.1.2020–31.12.2022 L:lla 1557/2019.», and what it said is gone. The adapter dates a placeholder by the day it names, prints it without the «tuli/tulee voimaan» clause, and leaves it out of a version's identity, so that three documents wording one repeal three ways still yield one row.

**C5. The past a version shows is not reliable; the future only until the next version.**
- *Past.* Once a temporary wording has lapsed, Finlex prints the permanent wording as if it had never been set aside. Tuloverolaki 93 § in `fin@20240702` gives, as the predecessor of the 2024 wording, the 2015 one («7 000 euroa … 750 euroa»); in 2023 the law was a temporary «8 400 euroa», which that version no longer prints.
- *Future.* Statute 619/2021 set the basic allowance at 3 540 euros from 2023. Statute 1123/2022 made it 3 870 before that day came. A version of late 2021 honestly announces 3 540 for 2023.

Hence `wordings.vouched`: a version is believed for the law of the day it was made (the date of issue of its statute), for what was then known to come **up to the day the next ingested version was made**, and for nothing that had already ended. A period reaching past the next version is left open for that version to close.

**C6. Old versions are rebuilt, not frozen.** `dateConsolidated` is the rebuild date; the `amendedBy` table of `fin@20240702` lists statutes of 2026; its notes say «tuli voimaan 1.1.2025» in the past tense. A version is the text between two statutes as the editors last left it, re-rendered since. Nothing in the adapter relies on a version being what Finlex showed on a given day.

**C7. An `eId` can be wrong, and a chain of wordings can be interrupted.** The slot of an element is read from its `eId`, and the archive of this ingest (164 documents, 93 of them numbered versions) showed where that fails. The four cases below are real payloads; the first three were loaded wrongly before the rules that follow, the fourth is why the obvious fix would have been wrong:

| Where | What Finlex serves | Read by the `eId` alone |
|---|---|---|
| Työttömyysturvalaki 5 luku, four versions (`fin@20240401`, `fin@20241102`, `fin@20251472`, `fin@20260537`; right in `fin@20231301` and `fin@20260709`) | 4 § («Palkansaajan työssäoloehdon kertyminen», the 930 euro month of statute 1300/2023) under the `eId` `…chp_5__sec_6v20231300`; its `<num>` says «4 §» | 6 § (the entrepreneur's entitlement) carried the text of 4 § from 2024 to 2026, and 4 § kept its old wording |
| Laki työttömyysetuuksien rahoituksesta 14 §, five versions | the wording before the 2023 re-enactment («14 § on kumottu L:lla 30.12.2015/1653.») as `…sec_14v20220678_2`, right after «Aiempi sanamuoto kuuluu:» | a second unit «14 § (2)», repealed, beside the 14 § in force |
| Lapsilisälaki 7 §, `fin@20221226` | the temporary fifth subsection of 2023 as `…subsec_1v20221226`; its note says «L:lla 1226/2022 lisätty 5 momentti on väliaikaisesti voimassa 1.1.2023–31.12.2023» | subsection 1 («Lapsilisä on lasta kohden 94,88 euroa») replaced for the whole of 2023 |
| Tuloverolaki 105 a §, `fin@20221315` | its four wordings printed as two, then the two wordings of 105 §, then the other two; every `eId` right | nothing wrong — but a rule requiring wordings to be adjacent would make the last two a second, still-in-force 105 a § |

The rules adopted (`wordings.slot_key`, `Provisions._rehome`), each checked against the whole archive before use:

- **A section is the section its printed number says.** Of 17 794 archived section elements, `<num>` and `eId` name the same section in 17 783, disagree in 9 (the first two rows above, in several versions each) and 2 have no number. Where they disagree the number is right. The slot of a section is therefore named from `<num>` («105 a §» → `sec_105a`), which is the same name wherever the two agree, and from the `eId` only when there is no number. Chapters agree in all 1 451 cases.
- **Below the section there is no number to read**, so the `eId` names the slot, wordings of one slot need not be adjacent (row 4), and one exception is made: an element printed away from its slot whose own dating note names another provision («5 momentti» against `subsec_1`, row 3) is a slot of its own. In the 996 notes of the 93 versions that end «Aiempi sanamuoto kuuluu:», the next element has the same slot name 989 times; the 7 others are rows 2 and a note after Työttömyysturvalaki 1 luku 5 § 11 kohta that is followed by 10 a kohta, so "the element after the note is the earlier wording" is not a rule either.
- One of the verification queries of §7 states the property all of this protects: the text of every section version opens with the number its citation ends with.

### D. Acts with no versions: yearly acts, decrees, and three more traps

- **A never-amended act is in the consolidated collection with no version**: `statute-consolidated/2024/701/fin@` (and `fin@latest` answers the same). Its metadata gives the entry into force (`2025-01-01`) and, for a temporary act, the last day (`<finlex:dateInForceEnd date="2025-12-31"/>` on 694/2024). So a yearly act is read from the consolidated collection, as one version from its entry into force. Reading it "as published" was not needed for these.
- **Most yearly acts never end.** The tax scale acts and the pension contribution decrees have an entry into force and no end, and are not repealed: on 30 June 2025 the scale acts of 2022, 2023, 2024 and 2025 are all in force, each for the assessment of its own year. `validity @> date` alone does not pick the year's scale; the title and the text do («Vuodelta 2025 toimitettavassa verotuksessa …»). The health insurance contribution acts and decrees do carry an end date. No end is invented for the others.
- **An act amended only later keeps its first text as `fin@`** beside the numbered versions (1296/2023: `fin@` and `fin@20260054`). The version list shows both; `fin@` is current from the act's own entry into force.
- **Two acts are titled «Laki vuoden 2023 tuloveroasteikosta».** 620/2021 was enacted in June 2021 with the health and social services reform (first band 13,26 %) and repealed by 1122/2022 on the day both were to start. Finlex gives 620/2021 no `inForce` at all, only `<finlex:repealedBy>` with the date 2023-01-01. The adapter records the instrument with no units and `metadata.never_in_force = true`; without that guard the 2023 scale would have two answers.
- **A consolidated record can hold no text**: `<body><hcontainer name="contentAbsent"/></body>` on the three 2021 decrees tried (1016/2021, 937/2021, 938/2021), with their dates in the metadata. The text is in the as-enacted collection, whose metadata has no dates. The parser sends the run to `2021/1016/alkup` (the act as enacted) with the dates the record stated.
- **An amending statute exists only as enacted**: `statute-consolidated/2024/702/fin@latest` answers 404. The fetcher falls back to `statute/2024/702/fin@`. Such a text has no `eId`, marks what it omits of the amended act (`<hcontainer name="omission"/>`, kept as «– – –»), and prints its commencement after the sections; its metadata has no entry into force, which is read from the sentence «Tämä laki tulee voimaan 1 päivänä tammikuuta 2025» alone (the same clause goes on to date single provisions: «Lain 64 a § … on voimassa 31 päivään joulukuuta 2029»).
- **Decrees and decisions are in the same collections** (`finlex:typeStatute` = `act`, `decree`, `decision`, …). `typeStatute` does not say who issued a decree; the title does («Valtioneuvoston asetus …», «Sosiaali- ja terveysministeriön asetus …»), and `instrument_type` is derived from both: `laki`, `valtioneuvoston_asetus`, `ministerion_asetus`, `paatos`.

### E. Text structure (drives the parser)

- Hierarchy: `part` (osa) › `chapter` (luku) › `section` (pykälä, «124 §») › `subsection` (momentti, unnumbered) › `paragraph` (kohta, «1)») › `subparagraph` (alakohta, «a)»), with `intro` and `wrapUp`; headings are `heading` and `crossHeading`. **One unit per section.**
- Every element that can be amended has an `eId`, a path of `__`-joined parts each ending in the statute that last changed it: `part_6__chp_1__sec_124__subsec_3v20260393`. `finlex:originalVersionLabel="22.5.2026/393"` is the label finlex.fi prints after an amended provision; the unit text keeps it, after the number for a whole section («124 a § (22.5.2015/654)») and at the end of a subsection or paragraph.
- **Numbering restarts per chapter in some acts.** Tuloverolaki numbers sections straight through («TVL 124 §»); Sairausvakuutuslaki and Työttömyysturvalaki start from 1 in every chapter, so a section is cited with its chapter («SVL 11 luku 1 §»). The form is read off the act's numbering: sections restart per chapter when more than one chapter has a «1 §» (and chapters per part when more than one part has a «1 luku»). It was first decided by whether numbers collide within one document, which made it a property of the version: one twice-printed chapter turned every citation of that version into «SVL III OSA 12 luku 9 a §».
- **A chapter can be replaced whole.** Sairausvakuutuslaki chapter 9 was rewritten on 1 August 2022 (the family leave reform) and `fin@20220503` prints both wordings. A section of the old chapter with no counterpart in the new one (12 §) ends that day; one present in both (1 §: «Oikeus vanhempainpäivärahaan», then «Oikeus raskausrahaan») is one unit with two versions. The section is looked up through whichever wording of the chapter holds it.
- The printed number is kept as printed in the text («1§» in a 2021 version of Työttömyysturvalaki 13 luku) and normalised in the citation («TTL 13 luku 1 §»).
- Tables are `table/tr/td/p`; a row is rendered on one line (`| 21 200 | 2 679,68 | 19 |`). Amounts are grouped with spaces, sometimes no-break ones: all whitespace is collapsed to one plain space.
- **In force and applied are two dates.** Statute 1300/2023 took effect on 1 January 2024 and its 930 euro work condition applies to conditions met from 2 September 2024 (the Country Report dates the change «since September 2024»). The version starts on 1 January 2024; the September date is in the clause below.
- **The application rule is not in the section.** It is in the amending statute's commencement clause, printed once per statute at the end of the document (`entryIntoForce_20240702`): «Lakia sovelletaan ensimmäisen kerran vuodelta 2025 toimitettavassa verotuksessa.» This is Finland's equivalent of the French NOTA. Each unit version ends with the clauses of the statutes its wording comes from, under «Muutossäädösten voimaantulo ja soveltaminen:»; a clause is quoted whole up to about 900 characters and then cut at a paragraph, marked `[…]` (the clause of 1141/2025 goes on about company bicycles for 800 characters).
- No annex (liite) occurred in the acts ingested; an annex would currently be ignored (open point 5).

### F. Other official outputs

- **Bulk archives** (`finlex.fi/en/open-data/download-materials`): 4,1 GB for the consolidated statutes, 12,7 GB for the Statute Book, rebuilt daily. Not downloaded; the API serves single documents.
- **Swedish** (`swe@…`): authentic alongside Finnish, same structure, same version ids. Not ingested: one authentic language is enough for retrieval, and English is produced by the translation job.
- **English translations** (`statute-foreign-language-translation`): unofficial, not kept current. Not used.
- **Authority regulations** (`/akn/fi/doc/authority-regulation/…`, including `tax-administration`): a separate collection, partly PDF. Not read by this adapter. Tax Administration *decisions* published in the Statute Book (fringe benefit values: 623/2024; tax-exempt travel allowances: 627/2024) are ordinary statutes and are ingestible.

### G. Administrative sources (parameter values)

- **Kela** (kela.fi): the euro amounts of index-linked benefits for a year (national pension 775,70 €/month in 2024, basic unemployment allowance, minimum daily allowances). The acts state base amounts and «Laki kansaneläkeindeksistä» (456/2001) the indexation rule; the index point number of a year and the resulting amounts are Kela publications. The freeze of 2024–2027 is an act (1296/2023, ingested).
- **Verohallinto** (vero.fi): applied rates, the yearly decisions above, and guidance (ohje).
- **Municipal and church tax rates**: decided by each municipality and parish; EUROMOD uses averages (Kuntaliitto, Church Council). No act to cite.

## 3. Recommended design (as built)

**Source ids** (`fetcher.py`):

| `cli instrument fi …` | Fetches | Parsed as |
|---|---|---|
| `1992/1535` | `statute-consolidated/1992/1535/fin@latest`; on 404, `statute/1992/1535/fin@` | an act with versions: nothing is loaded, the `amendedBy` dates are handed to the version list. An act without versions, or as enacted: the text itself. A record with no text: a reference to `…/alkup`. |
| `1992/1535/versions` | every page of the version list, merged and archived as one JSON document | the versions to fetch, oldest first, each told the day the next one was made |
| `1992/1535/fin@20240702` | one consolidated version | units and versions |
| `2021/1016/alkup` | `statute/2021/1016/fin@` | the act as enacted, with the validity the consolidated record stated |

**Sampling.** As for the Netherlands, the whole act is republished per version, so versions are sampled: the one current on 1 January and on 1 July of 2022 to 2026 (`versions.POLICY_DATES`), and the newest. Tuloverolaki: 10 of 89. The validity loaded is each wording's own, never the sampling date; a wording that came and went between two sampled versions is missed (the earlier one is then held too long).

**From a version to `legal_unit_versions.validity`.** For each section, `Provisions.timeline` takes the text at every date on which one of its wordings starts or lapses, merges equal neighbours, and drops any date at which some slot has no wording the document prints (so a document never claims history it does not show). `vouched` keeps the periods of the version's own time (C5). Each period is one `VersionIR`: `valid_from` its first day, `valid_to` the next change or `None`.

**No overlapping versions of an unchanged unit.** `source_version_id` is `<unit id>:<sha256 of the legal text, 20 hex>`. The loader looks a version up by that id first, so a section that reads the same in two sampled versions is one row. Versions are loaded oldest document first (which is why the newest text is fetched twice: once to plan, once last): the row is created by the document nearest the change, which is the one that still has the editors' note with the provision's own date (C3). A later document that dates the same text from the table instead finds the row and changes nothing. A text that holds twice (a temporary wording lapses, the old one returns) gets `@<date>` appended the second time.

**Units.** `unit_type='pykala'`; `path` from the containers' `eId` and the section's printed number (`part_6.chp_1.sec_124`); `national_id` = `1992/1535/part_6.chp_1.sec_124`; `citation` = short label + number («TVL 124 §», «SVL 11 luku 1 §»). `parser.KNOWN_ACTS` holds a label only where it is certain: the abbreviations TVL, SVL, TTL, KEL, TyEL, YEL, MYEL, and three acts whose title is one word. Every other act is cited by title and number («Laki toimeentulotuesta (1412/1997) 7 §», «Laki vuoden 2025 tuloveroasteikosta (701/2024) 1 §»); the resolver also accepts the everyday names («toimeentulotukilain 9 §»). A repealed section is a version with `version_status='repealed'` and the placeholder as text.

**Resolve.** A known abbreviation or title (TVL, «sairausvakuutuslain»), else the statute number in the citation («(701/2024)», number first) → the bare id. No lookup service is needed.

**URL routing and the scout.** `FI_URL_SOURCE`: domain `finlex.fi`; `id_pattern` matches `<year>/<number>` only after a statute path segment (`/lainsaadanto/`, `/saadoskokoelma/`, `/lagstiftning/`, `/forfattningssamling/`, `/legislation/`, `/collection/`, `/eli/sd/`, `/statute/`, `/statute-consolidated/`), by lookbehind so that the match is the id alone.

**Freshness canaries** (`resolver.canary_facts`), each checked against the Country Report (Y16):

| System year | Fact | Value in the corpus | CR |
|---|---|---|---|
| 2022 | Laki vuoden 2022 tuloveroasteikosta (1131/2021) 1 §, from 2022-01-01 | bands from 19 200, 28 700, 47 300, 82 900 | Table 2.38 |
| 2023 | Laki vuoden 2023 tuloveroasteikosta (1122/2022) 1 §, from 2023-01-01 | 0, 19 900, 29 700, 49 000, 85 800 | Table 2.39 |
| 2024 | Laki vuoden 2024 tuloveroasteikosta (1193/2023) 1 §, from 2024-01-01 | 0, 20 500, 30 500, 50 400, 88 200, 150 000 | Table 2.40 |
| 2025 | Laki vuoden 2025 tuloveroasteikosta (701/2024) 1 §, from 2025-01-01 | 0, 21 200, 31 500, 52 100, 88 200, 150 000 | Table 2.41 |
| 2026 | TVL 106 §, latest version from 2026-01-01 | basic allowance 4 265 (3 740, 3 870, 3 980, 4 115 for 2022–2025) | Table 2.36 |

## 4. What transposes from the FR, LT and NL findings

- **Same triangle, one corner.** Portal (human) and API (machine) are the same publisher and the same data; there is no community mirror to distrust and no resolver database to keep fresh.
- **The NL lesson holds and is sharper.** In BWB an article carries its own start date and version id. In Finlex neither exists as a field: the start is in a table, a note or a clause, and the version id had to be made (a hash of the legal text).
- **The FR lesson holds in a new form.** "Mirrors lie about what is in force" becomes "a version tells the truth only about its own time" (C5).
- **The LT/ES lesson (acts the consolidated source does not carry) applies only to amending statutes and to records with no text.** Yearly acts are consolidated.

## 5. Seed rows

Present since migration `0011_ee_fi_it.sql`: jurisdiction `FI`, source `FI-FINLEX`, languages `fi` (`fts_fi`) and `sv` (`fts_sv`). Nothing to add.

## 6. Open points

1. **Index-linked benefit amounts have no act to cite** (§2G): national pension, guarantee pension, basic unemployment allowance and labour market subsidy, minimum parental and sickness allowances, study grant, housing allowance parameters tied to the KEL index. The acts give the base amounts and the rule: Työttömyysturvalaki 6 luku 1 § has read «Peruspäiväraha on 33,33 euroa päivältä» since 2020, where the Country Report holds 34.50 (35.72 from August 2022) for 2022 and 37.21 for 2023 to 2025. Either Kela's yearly amounts are contributed as guidance (`tiedote`), or those parameters are curated `national_team`. Not decided here.
2. **Municipal and church tax rates** are averages of local decisions: `national_team`.
3. **Provision-specific commencement without a note** (C3): for a change older than the notes Finlex still prints, the start falls back to the statute's table date, which can be too early (619/2021: by 18 months). Inside the sampled window the document nearest the change has the note. Reading the commencement clause's own exceptions («Sen … 106 ja 108 § … tulevat kuitenkin voimaan vasta 1 päivänä tammikuuta 2023») would close this; it is free text and was not attempted.
4. **A wording that lived between two sampled versions** is missed. Työttömyysturvalaki 11 luku 4 b § was temporary until 31 December 2021 and again from 31 January to 28 February 2022: the version sampled for 1 July 2022 only prints «4 b § oli väliaikaisesti voimassa 31.1.2022–28.2.2022 L:lla 86/2022.», so the corpus has no text for those four weeks (the one gap in 2 055 units; it fails empty, not wrong). Sampling more dates is a one-line change in `versions.POLICY_DATES`.
5. **Annexes (liite)** were not met in the acts ingested and are not parsed. A decree that puts its table in an annex would lose it.
6. **A temporary section's last printed wording outlives it** when Finlex gives the window only on the newer wordings: Tuloverolaki 124 b § is «voimassa väliaikaisesti 31.12.2029 saakka» on its 2025 and 2026 wordings, and the timeline goes back to the 2023 wording on 1 January 2030. Far future; the next versions will correct it.
7. **An amending statute as enacted is never closed.** Its sections are valid from its commencement, open-ended, with `amendment_note.as_enacted = true`; a later amendment of the same provision is not marked on it. The consolidated act is the text in force.
8. **A commencement clause that was itself amended is quoted with its earlier wording.** 19 of the 8 904 clauses read (Tuloverolaki, Sairausvakuutuslaki, Työttömyysturvalaki) print the clause, then «[Finlex: L:lla 1300/2022 muutettu voimaantulosäännös tuli voimaan 1.1.2023. Aiempi sanamuoto kuuluu:]», then the wording before («… on voimassa 31 päivään joulukuuta 2027»). 20 unit texts carry such a clause. The marker is there, the two wordings are not separated into dated versions as sections are.
9. **A temporary wording extended late could leave an empty stretch.** A version closes a temporary wording on the last day it states when that day falls before the next version ingested; the loader never lengthens a closed version. If the extension were published in between and only a later sampled version knew it, the days between the two end dates would have no text. Not met: Sairausvakuutuslaki 18 luku 35 § was extended three times (30.6.2022, 31.12.2022, 30.6.2023) and is one unbroken version to 1 July 2023, because each version's stated end lay beyond the next version.
10. **Swedish** is not ingested.
11. **Authority regulations** (Tax Administration, Kela) outside the Statute Book are not read.
12. **Short labels.** Seven acts in the anchor set have well-known everyday names (toimeentulotukilaki, asumistukilaki, takuueläkelaki …) that are not their titles. They are not used as citations; adding one is a line in `KNOWN_ACTS` followed by `cli reparse FI`.

## 7. Status (2026-11-27)

The adapter is built (`countries/fi/`: `adapter.py`, `fetcher.py`, `parser.py`, `resolver.py`, `akn.py`, `versions.py`, `wordings.py`), with 85 tests on trimmed real payloads (`tests/test_fi_parser.py` 67, `tests/test_fi_fetcher.py` 18; every parser fixture is an archived payload with whole elements removed and no text inside a kept element touched), and the 41 instruments of §1 are in the local database. Still to do outside the adapter: the scout entry (`scout_sources.py`), the Country Report, embeddings, translation, and the curation overlay.

```sh
cd Nomotheca-RAG/ingest
DB=postgresql://jrc:jrc@localhost:5434/legislation

# The substantive acts (each: newest text, version list, up to 11 versions; 30–60 s)
for id in 1992/1535 2004/1224 2002/1290 2007/568 2010/703 1992/796 2014/938 2007/571 1997/1412 1994/65 \
          1996/1128 1998/555 2006/395 2006/1272 2006/1280 1993/477 2001/456 2016/771 2012/484 2023/1296; do
  uv run python -m nomotheca_ingest.cli instrument fi "$id" -d "$DB" | tail -2
done
# The yearly acts and decrees (one request each; three of 2021 take two)
for id in 2021/1131 2021/620 2022/1122 2023/1193 2024/701 2025/1140 \
          2021/1016 2022/921 2023/1026 2024/694 2025/1026 \
          2021/937 2022/903 2023/1008 2024/621 2021/938 2022/882 2023/1009 2024/622 2024/573 2024/574; do
  uv run python -m nomotheca_ingest.cli instrument fi "$id" -d "$DB" | tail -2
done
uv run python -m nomotheca_ingest.cli canary FI -d "$DB"        # 5 checked, 0 not ok
uv run python -m nomotheca_ingest.cli reparse FI -d "$DB"       # after a parser change: 2 minutes, no request
```

**Rebuilt from the archive, not from the network.** The corpus above is 254 archived responses, fetched once (none refused, no 429). Every parser correction after that was applied by deleting Finland's units and replaying the 254 stored responses with `cli reparse FI`. A replay of a loaded corpus changes no validity and no status; on the first replay the printed text of 2 of 2 855 versions changes (a text that holds twice, see §3: the editors' lines come from another document), and a second replay changes nothing. The `texts_changed` figure `reparse` prints is not that number: it stays near 15 000 on every replay, because it looks a version up by the snapshot it was last loaded from, and here several documents assert the same version.

**Checks run on the loaded corpus** (2026-11-27):

| Check | Result |
|---|---|
| overlapping versions of one unit | 0 |
| empty texts; units without a version; duplicate citations within an act | 0; 0; 0 |
| acts cited in more than one form; version labels differing from the unit's citation | 0; 0 |
| section versions whose text does not open with the number in their citation | 0 of 2 855 |
| units with a hole between two versions | 1: Työttömyysturvalaki 11 luku 4 b §, January–February 2022 (open point 4) |
| units whose last version is closed | 40: temporary provisions (TVL 64 a, 92 e, 127 f, 127 g §; SVL 3 a luku; the old SVL 9 luku) and the dated yearly acts |
| versions per unit | 1: 1 513 units; 2: 382; 3: 106; 4: 30; 5 to 8: 24 |
| versions starting after today | 61 (amendments published, not yet in force) |

**Point-in-time, against the Country Report (Y16):**

| On 30 June | TVL 106 § basic allowance | TVL 125 § work income credit | Lapsilisälaki 7 § single parent | SVL 9 luku 1 § |
|---|---|---|---|---|
| 2022 | 3 740 | 13 %, max 1 930 | 63,30 | Oikeus vanhempainpäivärahaan |
| 2023 | 3 870 | 12 %, max 2 030 | 63,30, and 68,30 «vuonna 2023» | Oikeus raskausrahaan (from 1.8.2022) |
| 2024 | 3 980 | 12 %, max 2 140 | 73,30 | 〃 |
| 2025 | 4 115 | 18 %, max 3 225 | 73,30 | 〃 |
| 2026 | 4 265 | 18 %, max 3 430 | 73,30 | 〃 |

The first three columns are Tables 2.36, 2.43 and 2.16 of the report for 2022 to 2025; the fourth is its «new family leave reform». The yearly scales are in §3.

**Context headers:** `Tuloverolaki > TVL 106 § (vig. 2025-01-01)`, `Sairausvakuutuslaki > SVL 9 luku 1 § (vig. 2022-08-01)`, `Laki vuoden 2025 tuloveroasteikosta > Laki vuoden 2025 tuloveroasteikosta (701/2024) 1 § (vig. 2025-01-01)`.

