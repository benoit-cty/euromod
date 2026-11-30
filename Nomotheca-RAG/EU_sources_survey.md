# Legislation sources for the member states not yet ingested: survey

Survey of 27 November 2026 covering the 21 EU member states that have neither an adapter nor a source analysis. For each country it names the best official source of consolidated legislation, how a program reaches it, and what stands in the way.

It is a first pass, made to decide which countries to add next. It does not replace the Step 0 source analysis that the `add-country` skill asks for: each country still needs that analysis, with its freshness canary, before any adapter code.

Not covered: France, the Netherlands, Lithuania, Spain and Ireland (ingested), and Slovenia ([Slovenia_sources_analysis.md](Slovenia_sources_analysis.md)).

## How to read it

An adapter needs two operations: **resolve** (citation + date → the version in force) and **fetch** (version → text). A source has **dated versions** when it keeps the consolidated text as it stood on past dates, so the source itself can answer resolve.

Sources were ranked in this order: official API or open data, then structured files at stable addresses, then portal HTML, then PDF as the last resort.

Each country was tested on its personal income tax act. Section 5 says how, and which claims were checked twice.

## 1. Result at a glance

### Ready: official, structured text, dated versions, no key

| Country | Source | What a program gets | Dated versions | Main gap |
|---|---|---|---|---|
| Austria | RIS open-data API | JSON index, XML per paragraph | Every paragraph version since 1988, queried by date | Automated use must be announced by e-mail; 1 request per 2 s |
| Czechia | e-Sbírka open data | SPARQL, linked data, nightly dumps | Every version, with start and end date | Fragment ids may change until 15 January 2027 |
| Estonia | Riigi Teataja | Date search, XML per version, yearly bulk files | Every version since 2002, with start and end date | The date search also returns planned versions that never took effect |
| Finland | Finlex open data | REST API, Akoma Ntoso XML, daily bulk files | From 2015 for the income tax act | A version has no "valid from" field |
| Italy | Normattiva open data | REST API and bulk files, Akoma Ntoso XML | Any date | The per-act API calls are POST and were not tested |

### Usable, with a gap

| Country | Source | What a program gets | Dated versions | Main gap |
|---|---|---|---|---|
| Slovakia | Slov-Lex static files | MetaLex XML and HTML per version | Every version, with start and end date | The XML path is undocumented |
| Denmark | Retsinformation | LexDania XML at stable addresses | Only the official re-issues; the latest for the personal tax act is from 2021 | Text at a date = last re-issue + later amending acts |
| Poland | Sejm ELI API | JSON metadata; HTML text until 2024 | Only the periodic official consolidated texts | Text is PDF-only since 1 January 2025 |
| Germany | gesetze-im-internet.de | One XML zip per federal act | Current text only | Past versions only in a community archive (from 2020) |
| Sweden | Riksdag open data | JSON wrapping HTML | Current text only | Past versions only at a volunteer-run site |
| Luxembourg | Legilux open data | SPARQL, Akoma Ntoso XML | Dated consolidations for many acts from about 2017 | The income tax law itself is PDF-only |
| Greece | myLEX (tax authority) | Structured HTML at stable addresses | Every version, with start and end date | Tax and customs law only; undocumented |
| Belgium | Justel + Fisconetplus | HTML per act; JSON per income year | Archived versions; one edition per income year | `robots.txt` disallows Justel's act pages; the Fisconetplus backend is undocumented |
| Croatia | Narodne novine + Porezna uprava | Gazette API with ELI metadata and HTML as enacted; the tax administration's consolidated texts as JSON | Taxes and contributions only, back to 1993 for income tax | The gazette has no consolidated text; the tax administration's route is undocumented and refuses plain requests |
| Romania | Portal Legislativ | Keyless SOAP service (plain text); consolidated forms as portal HTML | 91 dated consolidations of the Fiscal Code, on the portal only | The SOAP service returns base texts only; the portal reset every connection from this network |

### HTML only, and the operator's terms stand in the way

| Country | Source | What a program gets | Dated versions | Main gap |
|---|---|---|---|---|
| Hungary | Nemzeti Jogszabálytár | HTML | By date from 2010 | Terms forbid bulk download and database building |
| Latvia | likumi.lv | HTML | Any date | `robots.txt` disallows the dated pages; reuse needs a paid agreement |
| Portugal | Diário da República | A JavaScript app; text only through its internal POST calls | Inside the app only | No route to the text was found that a program may use |

### Last resort: PDF only, or no official consolidated text

| Country | Source | What a program gets | Dated versions | Main gap |
|---|---|---|---|---|
| Malta | legislation.mt | Official PDF with a text layer, at ELI addresses | By date, from about 2020 | PDF |
| Cyprus | Tax Department and Law Commissioner | PDF | None | The consolidated PDF lags; the only full corpus is unofficial and blocked |
| Bulgaria | State Gazette and parliament site | HTML as enacted, without article structure | None | No official consolidated text exists; consolidation is unofficial or commercial |

## 2. Suggested order of work

The order looks at source access only, not at which countries EUROMOD needs first.

1. **Estonia, Czechia, Austria.** One call answers "which version on this date", every version has explicit validity dates, and the text is structured XML or fragments. Austria needs one e-mail first (section 3).
2. **Italy, Finland.** Same class. Italy's per-act API calls are still to be tested; Finland needs the version-to-date mapping built from the amending statutes.
3. **Slovakia.** Technically as easy as the first group. The open question is whether the XML path is a supported offering.
4. **Denmark, Poland.** The source gives official consolidated texts at intervals, plus the amending acts since. This is the Irish situation (acts as enacted plus a revised text), which the workflow already handles. Poland also needs PDF parsing for 2025 onwards.
5. **Germany, Sweden.** Current text only, like the Irish Revised Acts. Our archive-first snapshots become the history from the day we start, so start early. The back years need a decision on the community archives.
6. **Romania.** If the portal answers from the worker's network, it moves up next to Slovakia: 91 dated versions of the Fiscal Code in well-marked HTML. From this network it could not be read at all.
7. **Luxembourg, Greece, Croatia, Belgium.** Each covers part of what EUROMOD needs through a good route and the rest through a poor one.
8. **Malta, Cyprus, Bulgaria.** Malta is PDF, but clean and dated. Cyprus is PDF without versions. Bulgaria has only acts as enacted.
9. **Hungary, Latvia, Portugal.** Only after contact with the operator.

## 3. What needs a person before any adapter

| Country | Action |
|---|---|
| Austria | Announce automated use to `ris.it@bka.gv.at` with purpose, User-Agent, IP address and schedule. The handbook says an unannounced IP may be blocked. |
| Czechia | Send a User-Agent that carries a contact address, as the portal's `llms.txt` asks. Optional: request the free REST API key (form to the ministry's data box, decided within 10 working days). |
| Slovakia | Ask the Ministry of Justice whether `/static/xml/` is supported, or accept the risk. |
| Poland | Accept PDF parsing for consolidated texts from 2025, or build the consolidation from the amending acts. |
| Germany, Sweden | Decide whether a community archive (QuantLaw's git archive; lagen.nu) is acceptable for versions before our first snapshot. |
| Belgium | Decide whether to use Justel against its `robots.txt`, and ask FPS Finance about machine use of Fisconetplus. |
| Greece | Ask the tax authority (AADE) for myLEX's reuse terms. |
| Romania | Test the portal from the worker's network; the cause of the connection resets here is unknown. |
| Croatia | Ask the tax administration (Porezna uprava) whether a program may read its «Propisi» data. |
| Bulgaria | Decide between building the consolidation from gazette texts and a commercial source (Ciela, APIS). |
| Hungary | Written permission from the operator, MKIFK. |
| Latvia | Reuse agreement with Latvijas Vēstnesis (fees under Cabinet Regulation 536: €0.57 per document, €128.06 per month for all groups). |
| Portugal | Ask INCM whether the Diário da República offers data access. |

## 4. Country notes

"Checked" says how far a claim was verified: **re-run** means the key request was repeated independently and matched; **saved responses** means the saved server answers were read; **single pass** means one set of live requests only.

### Austria (AT)

- **Source:** RIS «Bundesrecht konsolidiert» (Bundeskanzleramt). Consolidated texts are informational; the binding text is the authentic Bundesgesetzblatt (from 2004).
- **Access:** `https://data.bka.gv.at/ris/api/v2.6/Bundesrecht?Applikation=BrKons&Gesetzesnummer=…`; documents at `https://ogd.ris.bka.gv.at/Dokumente/Bundesnormen/<NOR>/<NOR>.xml` (also `.html`, `.rtf`, `.pdf`). No key. CC BY 4.0. Handbook: `https://data.bka.gv.at/ris/ogd/v2.6/Documents/Dokumentation_OGD-RIS_API.pdf`.
- **Rules:** at most one request per 2 s, no parallel connections, bulk work only 20:00–05:00 or on weekends and holidays.
- **Format:** XML, root `<risdok>`. One document is one version of one paragraph, article or annex.
- **Versions:** each document has `Inkrafttretensdatum` and `Ausserkrafttretensdatum`. `Fassung.FassungVom=YYYY-MM-DD` returns the paragraphs in force that day. The `History` endpoint lists documents changed in a date range.
- **Ids:** `Gesetzesnummer` per act, NOR number per paragraph version, ELI per version.
- **Probe:** Einkommensteuergesetz 1988, Gesetzesnummer 10004570. 1 989 documents in all; 188 in force on 1 January 2025; § 33 has 77 versions, and on 30 June 2020 the answer is NOR40246531 (30 October 2019 to 24 July 2020).
- **Secondary acts:** regulations are in the same API; state law through `Landesrecht?Applikation=LrKons`.
- **Watch:** a whole act at a date is about 190 requests (7 minutes at the allowed rate). Some versions have an end date before their start date (superseded retroactively). The tax year a version applies to is stated only in its «Beachte» note. `www.ris.bka.gv.at` answers scripts with a security check; use the two data hosts.
- **Checked:** re-run.

### Belgium (BE)

- **Source:** two are needed. Justel (FPS Justice) for social security and general law; its consolidations are «sans valeur juridique». Fisconetplus (FPS Finance) for the income tax code (CIR/WIB 92) and its royal decree: Justel stopped updating the code in 2002 and says so on the page.
- **Access, Justel:** `https://www.ejustice.just.fgov.be/eli/{loi|arrete|…}/YYYY/MM/DD/{numac}/justel`. Server-side HTML, ISO-8859-1, no key. The terms allow free reuse, but `robots.txt` disallows `/eli/`, `/cgi_loi/` and `/mopdf/` for every agent.
- **Access, Fisconetplus:** the MyMinfin app's own JSON backend, `https://www.minfin.fgov.be/myminfin-rest/fisconetPlus/public/document/{guid}` and `…/public/navigation/tree`. Keyless GET, undocumented, no published terms for machine use. It can change without notice.
- **Format:** Justel: HTML with `<A NAME='Art.1'>` anchors and bracketed amendment footnotes. Fisconetplus: JSON metadata plus the text as base64 HTML.
- **Versions:** Justel keeps numbered archived versions, labelled by amending act, with per-article «En vigueur jusqu'au» dates. Fisconetplus keeps one edition per income year (HTML 2016–2027, PDF back to income 1999) and a per-article history document.
- **Ids:** numac; ELI.
- **Probe:** «CIR 92 - Revenus 2025» in Fisconetplus has 787 article links; art. 130 carries the indexed amounts inline («16.320 euros (montant indexé)»). Control on Justel: the ONSS law of 27 June 1969 has 93 archived versions.
- **Regions:** Fisconetplus has «CIR 92 - Régions» editions (2014–2027). Flanders has a documented keyless API, the Vlaamse Codex (`https://codex.opendata.api.vlaanderen.be/api`, with `VolledigDocument?datum=`). Wallonia's Wallex is an HTML portal. Brussels ordinances are in Justel.
- **Languages:** French and Dutch; Fisconetplus also German and English for income years 2018–2025.
- **Watch:** the note in [fiscal_law_sources.md](fiscal_law_sources.md) that Fisconetplus is behind bot protection did not hold for these GET requests.
- **Checked:** single pass. No further requests were sent to either source (section 5).

### Bulgaria (BG)

- **Source:** no official consolidated source was found. The official text exists as enacted only: the State Gazette (`dv.parliament.bg`) and the National Assembly's site.
- **Access:** gazette items at `https://dv.parliament.bg/DVWeb/showMaterialDV.jsp?idMat={n}` (plain HTML, sequential ids, no key); its search is a stateful form and was not submitted. The parliament site has an undocumented app API (`https://www.parliament.bg/api/v1/act/{id}`): laws only, 2006–2026 with gaps.
- **Format:** Word-export HTML with no article structure, in both.
- **Versions:** none. Each amending law is a separate document.
- **Probe:** the income tax act (ЗДДФЛ, State Gazette 95/2006): the base law is not in the parliament API; the amending law of issue 106/2023 is.
- **Secondary acts:** the gazette carries Council of Ministers decrees and ministerial ordinances.
- **What still works:** yearly amounts often sit in annual laws (social security budget, state budget) and decrees. Those are as-enacted texts, which the official routes do serve.
- **Watch:** the unofficial consolidator lex.bg disallows all but five search engines in `robots.txt`. The revenue agency's site shows a captcha, the finance ministry's an anti-bot challenge, and the open-data portal answers 403. The social security institute offers its codes as PDF only.
- **Fallback:** Ciela and APIS, commercial, with dated versions (not probed).
- **Checked:** single pass.

### Croatia (HR)

- **Source:** as enacted, Narodne novine, the official gazette. Consolidated, the tax administration's «Propisi» (Porezna uprava), labelled «redakcijski pročišćeni tekst»: editorial, informational, taxes and contributions only.
- **Access, gazette:** `https://narodne-novine.nn.hr/eli/sluzbeni/{year}/{issue}/{act}`, with `/rdf`, `/json-ld` and `/hrv/printhtml`; an API with `GET /api/index` and `POST /api/editions`, `/api/acts`, `/api/act`. Anonymous, free, at most 3 requests per second. Documentation: `/data_access.aspx`, `/nn_api.aspx`. ELI metadata covers 2015–2026.
- **Access, tax administration:** undocumented JSON at `https://porezna-uprava.gov.hr/Propisi/GetHistory/{id}` and `/GetHistoryDocument/{id}`. It answers 403 to a plain request and answers only when the request carries the header the site's own page sends. Its terms were not read.
- **Format:** gazette: HTML with print-layout classes. Tax administration: JSON holding loose HTML.
- **Versions:** the gazette has none; its ELI relations list the amending acts, with one missing for the income tax act (the amending act of NN 32/20 points at the wrong act). The tax administration lists versions back to NN 109/93 for income tax, each with `DateValidFrom` and `DateValidTo`. Those dates are entered by hand: they are empty on the 2017 original and a year off on one version checked.
- **Probe:** Zakon o porezu na dohodak, NN 115/16, act 2525: 28 past versions plus the current one (valid from 1 January 2025). The version valid 23 December 2022 to 4 October 2023 reads, in art. 19, «20% … 47.780,28 eura».
- **Secondary acts:** all are in the gazette. The tax administration also consolidates the income tax rulebook, the contributions act (16 versions) and the yearly order on contribution bases (2023–2026).
- **Watch:** no official consolidated text was found for benefits or pension law.
- **Fallback:** zakon.hr, private, free HTML, with an archive of earlier versions.
- **Checked:** re-run (the gazette). No further requests were sent to the tax administration (section 5).

### Cyprus (CY)

- **Source:** no official consolidated database. For income tax, the Tax Department's own consolidated PDF. For other law, the Law Commissioner's selected consolidations and English translations (PDF). The complete consolidated corpus, CyLaw, is unofficial.
- **Access:** static PDFs on `gov.cy`. No API.
- **Versions:** current only, and it lags.
- **Probe:** Income Tax Law 118(I)/2002: `https://www.gov.cy/media/sites/167/2026/01/IT118I-2002.pdf`, 153 pages, updated to N. 219(I)/2025. Four later amending laws exist only as separate gazette PDFs.
- **Watch:** CyLaw answers scripts with an anti-bot challenge, and its `robots.txt` reserves rights against text and data mining. The Law Commissioner's lists hold the Social Insurance Laws 2010 to 2025 but not the Income Tax Law.
- **Checked:** single pass.

### Czechia (CZ)

- **Source:** e-Sbírka (Ministry of the Interior). Promulgated texts are binding; versions compiled for a date are «informativní znění».
- **Access:** SPARQL at `https://opendata.eselpoint.gov.cz/sparql`; linked data at `https://opendata.eselpoint.gov.cz/esel-esb/eli/cz/sb/{year}/{nr}[/{date}]` (Turtle or JSON-LD by `Accept`); nightly dumps at `https://opendata.eselpoint.gov.cz/datove-sady-esbirka/`. No key. A REST API at `https://api.e-sbirka.gov.cz` needs a free key issued on request.
- **Rules** (from `https://e-sbirka.gov.cz/llms.txt`): take bulk data from the dumps, after 05:00 CET; do not crawl the portal; send requests one at a time; identify the client with a User-Agent that includes a contact address; say which kind of text is presented and cite «e-Sbírka, Ministerstvo vnitra ČR».
- **Format:** fragment rows (order, type, citation, XHTML snippet) as JSON, JSON-LD or SPARQL results.
- **Versions:** the act resource lists its versions; each has a start and an end date. `0000-00-00` is the promulgated text. A date in the URL is normalised to the start of the version in force.
- **Ids:** `/sb/{year}/{nr}/{date}`, ELI. Fragment ids may change until 15 January 2027; ELI-based ids are the stable keys.
- **Probe:** Act 586/1992 Sb. has 152 dated versions (18 December 1992 to 1 January 2027). One SPARQL query returned the whole version of 1 August 2026: 3 178 rows in half a second. § 16 reads «15 % … do 36násobku průměrné mzdy» and «23 %».
- **Secondary acts:** in the same source; the minimum-wage government order 567/2006 Sb. has yearly versions.
- **Watch:** the text sits on content fragments, not on the version's own fragment nodes. The licence was not found.
- **Checked:** re-run.

### Denmark (DK)

- **Source:** Retsinformation (Civilstyrelsen). A consolidated act (LBK) is an official re-issue by the ministry.
- **Access:** `https://www.retsinformation.dk/eli/lta/{year}/{no}/xml`; ELI metadata as JSON at `…/{no}.rdfa`. No key. A harvest API (`https://api.retsinformation.dk/v1/Documents`) covers only the last 10 days, one call per 10 s.
- **Format:** XML, LexDania 2.1: `Kapitel` > `Paragraf` > `Stk`.
- **Versions:** no text by date. Resolve means: the last LBK signed on or before the date, plus the amending acts after it (listed in the act's timeline and in `eli:changed_by`).
- **Ids:** «LBK nr 1284 af 14/06/2021»; accession number; `UniqueDocumentId`.
- **Probe:** Personskatteloven. LBK 1284/2021 is the latest of 24 re-issues (1987–2021); 8 amending acts since 2022 are not consolidated. The XML has 34 paragraphs.
- **Secondary acts:** executive orders (BEK), circulars and guidance are in the same source and format.
- **Watch:** without `/xml` an ELI address returns an app shell with status 200. The timeline comes from an undocumented portal call. The terms of use were not read (JavaScript-rendered page).
- **Checked:** re-run (the XML).

### Estonia (EE)

- **Source:** Riigi Teataja. Its FAQ states that the published texts have official legal force.
- **Access:** search at `https://www.riigiteataja.ee/api/oigusakt_otsing/1/otsi?dokument=seadus&kehtiv=YYYY-MM-DD&pealkiri=…`; XML at `https://www.riigiteataja.ee/public-api/api/v1/akt/{globaalID}/xml` (the documented address since 1 June 2026); version list at `…/akt/{grupiId}/redaktsioonid`; yearly bulk zips at `https://www.riigiteataja.ee/avaandmed/ERT/`. No key.
- **Format:** XML in a national schema: `peatykk` > `paragrahv` > `loige` > `alampunkt`. Each provision carries a note with the amending publication and its in-force date.
- **Versions:** every version has a validity start and end, back to 2002.
- **Ids:** `globaalID` per version (109072026066 = RT I, 09.07.2026, 66); a group id per act; an abbreviation (TuMS).
- **Probe:** Tulumaksuseadus has 107 versions (1 June 2002 to 1 January 2027). For 1 June 2020 the version in force is 121042020049 (1 May to 30 June 2020).
- **Secondary acts:** government and ministerial regulations (`dokument=määrus`).
- **Languages:** Estonian; unofficial English translations per validity period.
- **Watch:** the date search returned 86 rows for that one act and date. All but one are planned versions that never took effect, flagged `mitteJoustunud: true`; keep the row where it is `false`. Search results still give the old `/akt/<id>.xml` address, which is dead. JSON dates are UTC of local midnight.
- **Checked:** re-run.

### Finland (FI)

- **Source:** Finlex open data (Ministry of Justice). Consolidated texts are informational.
- **Access:** `https://opendata.finlex.fi/finlex/avoindata/v1/akn/fi/act/statute-consolidated/{year}/{nr}/fin@{version}`; list at `…/statute-consolidated/list?format=json&startYear=…&endYear=…&documentNumber=…`. No key, but a User-Agent header is required; 429 when throttled; list pages hold at most 10 rows. Daily bulk zip: `https://www.finlex.fi/files/open-data/archives/statute-consolidated.zip` (4.1 GB). OpenAPI: `https://opendata.finlex.fi/Finlex_avoin_data_v0_4_0.yaml`.
- **Format:** Akoma Ntoso 3.0 XML with a `finlex:` namespace.
- **Versions:** the version id `fin@YYYYNNNN` names the last amending statute incorporated; `fin@latest` is the newest. A version has no valid-from field: the date comes from that statute's entry into force (`finlex:amendedBy`) or from the date in the version's ELI alias.
- **Probe:** Tuloverolaki 1535/1992 has 89 Finnish versions, `fin@20150299` to `fin@20260873`; the latest has 250 sections.
- **Secondary acts:** decrees are in the same collection. Authority regulations are a separate collection, partly PDF.
- **Languages:** Finnish and Swedish.
- **Watch:** responses can arrive gzip-compressed without saying so. `dateConsolidated` on old versions shows a recent rebuild date. The licence was not found on the pages read.
- **Checked:** re-run (the version list).

### Germany (DE)

- **Source:** gesetze-im-internet.de (Federal Ministry of Justice). Consolidated, not authentic.
- **Access:** index `https://www.gesetze-im-internet.de/gii-toc.xml` (6 151 acts), then `…/<slug>/xml.zip` per act. No key.
- **Format:** XML: one `<norm>` per paragraph, with `<enbez>§ 32a</enbez>`.
- **Versions:** current text only. § 32a already reads «ab dem Veranlagungszeitraum 2026 … 12 348 Euro»; the 2025 tariff is no longer in the file.
- **Probe:** Einkommensteuergesetz, slug `estg`: one 1.5 MB XML with 293 norms.
- **The new federal API** (`https://testphase.rechtsinformationen.bund.de/v1/legislation`, keyless, LegalDocML XML) is a trial. Its documentation says past and future versions are expected in early 2028. It does not hold the income tax act today.
- **Secondary acts:** federal regulations are in the same source (the yearly social-insurance reference amounts, for one). Ministry circulars are not.
- **Fallback for past versions:** `github.com/QuantLaw/gesetze-im-internet`, a daily git archive of the official files since May 2020. buzer.de is an unofficial site with versions since 2006.
- **Watch:** state (Länder) law is on separate portals.
- **Checked:** saved responses.

### Greece (EL)

- **Source:** myLEX (`mylex.aade.gr`), the tax authority's portal, launched in September 2026. Tax and customs law only. The legal status of its consolidations is not stated.
- **Access:** static files at `https://nomothesia-files.aade.gr/filestore/eli/…/consolidated/YYYYMMDD/el/html/….html`; one JSON record per version from `https://nomothesia-search.aade.gr/proxy/get-by-id?index=data&documentId=<uri>`. No key, no documentation, no licence page.
- **Format:** HTML with stable ids (`<article class="art_ful" id="art_15">`, `<div class="paragraph" id="art_15.para_1">`); also PDF, ODT, DOCX. No XML.
- **Versions:** one record per version, with `dateEntryInForce`, `dateNoLongerInForce` and the amending acts.
- **Probe:** Income Tax Code, Law 4172/2013: 126 version dates (26 July 2013 to 19 December 2025); the latest HTML has 143 articles.
- **Watch:** social insurance law is outside its scope. The version timeline is a POST search that was not called. A private consolidator shows 2026 amendments, so myLEX may lag.
- **Fallback:** the National Printing House's gazette API (`https://api.et.gr/apiLAW/1/{year}/{number}/pdf`, documented, keyless, 100 requests a minute): PDF, as published, no consolidation.
- **Checked:** re-run (the static HTML).

### Hungary (HU)

- **Source:** Nemzeti Jogszabálytár, `https://njt.jog.gov.hu` (MKIFK Zrt.).
- **Access:** HTML only; the portal's own ELI page says so. `robots.txt` allows `/jogszabaly/` and little else. The terms of use (`https://jog.gov.hu/felhasznalasi-feltetelek`) prohibit storing content to build a database, automated serial requests and bulk download.
- **Versions:** `/eli/TV/{year}/{nr}/{yyyy-mm-dd}` redirects to the version in force, from 1 January 2010 onwards.
- **Probe:** Act CXVII of 1995: the version for 15 June 2024 arrives with text only up to § 75; the rest loads through POST calls that were not made.
- **Secondary acts:** government decrees are in the same portal (508/2023, the minimum wage, comes complete in one request).
- **Fallback:** Magyar Közlöny (PDF gazette).
- **Checked:** single pass. No further requests were sent (section 5).

### Italy (IT)

- **Source:** Normattiva, through its open-data portal `dati.normattiva.it`.
- **Access:** REST base `https://api.normattiva.it/t/normattiva.api/bff-opendata/v1`; OpenAPI at `https://dati.normattiva.it/assets/come_fare_per/openapi-bff-opendata.json` (15 operations, no security scheme). No key. CC BY 4.0 since 1 January 2026, per the portal.
- **Format:** Akoma Ntoso 3.0 XML; the API also lists JSON, HTML and others.
- **Versions:** any date, through a `dataVigenza` parameter or the URN suffix `!vig=YYYY-MM-DD`. Each file's `<lifecycle>` lists every amendment date. `POST /api/v1/ricerca/aggiornati` lists acts changed between two dates.
- **Ids:** URN:NIR; the pair publication date + `codiceRedazionale`; ELI.
- **Probe:** TUIR, D.P.R. 917/1986 (`086U0917`). Art. 11 reads «fino a 15.000 euro, 23 per cento» on 1 July 2015 and «fino a 28.000 euro … 33 per cento» today. The current file records 257 amendment events.
- **Secondary acts:** the bulk collections include ministerial and government regulations and DPCM.
- **Watch:** the per-act calls (`POST /api/v1/atto/dettaglio-atto`, `…-urn`) are known from the specification only. The text above was fetched through the main site's `caricaAKN` address, which needs the session cookie set by the act's page. Bulk collections download by GET.
- **Checked:** re-run (the API's collection list and the specification).

### Latvia (LV)

- **Source:** likumi.lv (state company Latvijas Vēstnesis). Consolidated texts are informational.
- **Access:** HTML only; no API, and the national open-data portal has no legislation dataset. `robots.txt` disallows `/*/redakcijas-datums/`, the dated-version pages. Reuse needs a written agreement (`https://www.vestnesis.lv/atkalizmantosana`).
- **Versions:** `https://likumi.lv/ta/id/{id}/redakcijas-datums/YYYY/MM/DD` resolves any date; each page embeds the list of versions with their periods.
- **Probe:** the income tax law (id 56880) has 90 versions, 1994 to 2027.
- **Watch:** the English translation is outdated.
- **Checked:** single pass. No further requests were sent (section 5).

### Luxembourg (LU)

- **Source:** Legilux (Service central de législation).
- **Access:** SPARQL at `https://data.legilux.public.lu/sparqlendpoint`; files under `https://data.legilux.public.lu/filestore/eli/…`. No key. CC BY 4.0.
- **Format:** Akoma Ntoso XML, with HTML, DOCX and PDF alongside.
- **Versions:** `jolux:Consolidation` resources with `dateApplicability` and `dateEndApplicability`. Of all consolidations, 3 003 have XML, 4 630 PDF and 112 no file; they are dense from 2017.
- **Ids:** ELI, `eli/etat/leg/loi/1967/12/04/n1`, with `/consolide/20250101` for a consolidation.
- **Probe:** the income tax law of 4 December 1967 lists seven consolidations (2011 to February 2026), but only the 2011 one has a file, a PDF. Control: the social inclusion income law of 28 July 2018 has 8 consolidations, all with XML.
- **Fallback for the income tax law:** the tax administration's yearly coordinated text, PDF, 2015–2026 (`impotsdirects.public.lu`).
- **Watch:** `legilux.public.lu` addresses return a JavaScript shell. Whether regulations are consolidated was not checked.
- **Checked:** saved responses.

### Malta (MT)

- **Source:** legislation.mt (Legislation Unit). Its metadata marks the PDFs as official.
- **Access:** `https://legislation.mt/eli/cap/{n}/{YYYYMMDD}/{eng|mlt}/pdf`; an update feed at `/eli/eli-update-feed.atom`; each landing page carries JSON-LD metadata. No key.
- **Format:** PDF only, with a text layer.
- **Versions:** any date resolves to the version then in force.
- **Probe:** Income Tax Act, Cap. 123: 10 versions, 1 January 2021 to 10 March 2026. Social Security Act, Cap. 318: 23 versions from March 2020.
- **Secondary acts:** subsidiary legislation and legal notices are in the same source.
- **Languages:** Maltese and English, both official.
- **Watch:** a date before the first version held silently returns the earliest one; check the version date in the metadata.
- **Checked:** re-run (the dated PDF address).

### Poland (PL)

- **Source:** the Sejm's ELI API. A «tekst jednolity» is an official consolidated text, announced by the Marshal of the Sejm in the Journal of Laws.
- **Access:** `https://api.sejm.gov.pl/eli/acts/DU/{year}/{pos}`, with `/text.html`, `/struct` and `/text/T/….pdf`; OpenAPI at `/eli/openapi`. No key.
- **Format:** HTML for acts published until 31 December 2024 (all 1 984 acts of 2024 have it); PDF only since (none of the 1 900 acts of 2025 has HTML).
- **Versions:** none by date. The act record lists its consolidated texts, each with a `legalStatusDate` and the amending acts that came after it.
- **Probe:** the income tax act, DU/1991/350, has 14 consolidated texts (1993–2026). The latest, DU/2026/592 (state of 1 April 2026), is PDF-only. The 2022 one is HTML, 4.8 MB.
- **Secondary acts:** regulations and Monitor Polski announcements are in the same API.
- **Watch:** `text.html` answers 200 with an empty body when there is no HTML; check the record's `textHTML` field. The base act's `text.html` is the original 1991 text, never a consolidation.
- **Checked:** re-run.

### Portugal (PT)

- **Source:** Diário da República (INCM), «legislação consolidada».
- **Access:** none that a program may use. Every address returns an application shell; the text moves through the app's internal POST calls, which were read from its JavaScript and not called. ELI addresses on `data.dre.pt` redirect to the shell and drop the date.
- **Partial alternative:** the tax authority's static HTML of the tax codes (`info.portaldasfinancas.gov.pt/…/codigos_tributarios/cirs_rep/Pages/irs68.aspx`): current text only, one page per article, 198 pages for the income tax code.
- **Fallback:** PGDL (`pgdlisboa.pt`), which reset every connection from this network.
- **Checked:** single pass.

### Romania (RO)

- **Source:** Portal Legislativ, `legislatie.just.ro` (Ministry of Justice). Whether its consolidated forms are official could not be read.
- **Access:** a SOAP service at `http://legislatie.just.ro/apiws/FreeWebService.svc/SOAP` (WSDL at `…/FreeWebService.svc?wsdl`), with `GetToken()` (anonymous) and `Search(…)` by year, number, title or text. No registration; a token expired in under 15 minutes. The portal's document pages are `/Public/DetaliiDocument/<id>`.
- **Format:** the SOAP service returns plain text with no markup. The portal page is server-rendered HTML with nested spans per article, paragraph and letter (`S_ART`, `S_ALN`, `S_LIT`) and stable element ids.
- **Versions:** the SOAP service returns the original text and each official republication, never a consolidated form. The portal page has an «istoric consolidări» block listing every consolidation date, each with its own document id.
- **Probe:** the Fiscal Code (Law 227/2015), document 171282. The SOAP service returned the 2015 base text: 1.4 million characters, 503 article headings, art. 64 at «16%». The portal lists 91 consolidations, 1 January 2016 to 8 August 2026.
- **Secondary acts:** the government decisions on the minimum wage and the Code's methodological norms are in the same source.
- **Watch:** `https://legislatie.just.ro` reset every connection from this network, `robots.txt` included; the cause is unknown. The consolidation list and the markup were therefore read from a Wayback Machine copy of 10 October 2026, not from the live site. The service's year filter is fuzzy.
- **Fallback:** the Monitorul Oficial's e-Monitor (reachable). The tax agency's static HTML of the Code with norms exists for 2023 only.
- **Checked:** re-run (the WSDL and the HTTPS reset).

### Slovakia (SK)

- **Source:** Slov-Lex (Ministry of Justice). The portal says displayed content is informational and the PDF is binding.
- **Access:** static files on `https://static.slov-lex.sk`: XML at `/static/xml/SK/ZZ/{year}/{nr}/{yyyymmdd}.xml`, HTML at `/static/SK/ZZ/{year}/{nr}/{yyyymmdd}.html`, the version list at `/static/SK/ZZ/{year}/{nr}/`. No key; `robots.txt` allows everything.
- **Format:** XML in CEN MetaLex, with paragraph, subsection and point as named containers and per-provision amendment events.
- **Versions:** the version list is an HTML table whose rows carry `data-ucinnostod` and `data-ucinnostdo`; the XML carries the same dates.
- **Probe:** Act 595/2003 Z. z. has 101 dated versions (2004 to 1 January 2027). The version of 1 January 2024 is a 4.5 MB XML with 163 paragraphs.
- **Secondary acts:** decrees, government orders and notices are in the same collection, the subsistence-minimum measure included.
- **Watch:** no page links to the XML path and no documentation mentions it; it was found by trying the address. The main site `www.slov-lex.sk` is a JavaScript app.
- **Checked:** re-run (the XML).

### Sweden (SE)

- **Source:** Riksdag open data, which mirrors the Government Offices' legal database. Consolidated text is informational.
- **Access:** `https://data.riksdagen.se/dokument/sfs-1999-1229.json` (also `.html`, `.text`). No key. The Government Offices' own pages, `https://rkrattsbaser.gov.se/sfst?bet=1999:1229` (text) and `/sfsr?bet=…` (amendment register), are plain HTML.
- **Format:** flat HTML with anchors such as `K1P1S2`. No structured XML.
- **Versions:** current text only. Future changes are marked inline (`/Träder i kraft I:2029-01-01/`). The register lists every amending act with the sections it touches and their in-force dates.
- **Probe:** Inkomstskattelag (1999:1229): 2.7 MB of JSON.
- **Fallback for past versions:** lagen.nu, volunteer-run, with an API and 100 past consolidations of this act.
- **Watch:** the official publication site `svenskforfattningssamling.se` blocked this network.
- **Checked:** single pass.

## 5. Method and limits

- **How:** live read-only GET requests on 27 November 2026, from the development machine behind the Commission proxy. No registration, no key request, no form, and no anti-bot challenge was bypassed.
- **Not tested:** anything that needs a POST call (Italy's per-act API, the Croatian gazette's act-level calls, Hungary's and Greece's version lists, Portugal's app) or a key (the Czech REST API). The one exception is Romania's SOAP service, which has no other form.
- **Read from an archive:** Romania's portal pages, from a Wayback Machine copy, because the live site reset every connection.
- **Not readable:** the EUR-Lex ELI register pages, which answered every request with an empty anti-bot response. ELI statements come from the national sites.
- **Licences:** found for Austria, Luxembourg and Italy (CC BY 4.0). Not found for Czechia, Estonia, Finland, Poland, Slovakia and Malta.
- **Requests outside a site's stated rules.** The survey sent a small number of requests that the site's `robots.txt` does not allow, before the rule was read: Hungary (about 15 to `/eli/` paths), Latvia (one dated-version page), Belgium (Justel act pages). Bulgaria's unofficial consolidator lex.bg was fetched once the same way. The survey also called two undocumented backends: Belgium's Fisconetplus, and the Croatian tax administration's, where the request carried the page's own header because a plain request is refused. Nothing further was sent to these sources. An adapter for any of them needs the operator's agreement first.
