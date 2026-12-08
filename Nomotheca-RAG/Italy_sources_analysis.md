# Harvesting Legislation — Source Strategy (IT)

*Companion to [`11_database-model.md`](11_database-model.md), [`Lithuania_sources_analysis.md`](Lithuania_sources_analysis.md) (the template) and [`Netherlands_sources_analysis.md`](Netherlands_sources_analysis.md) (the closest relative: a source that versions whole acts). Question: where does the IT fetch skill get legal text from? Every finding below was verified hands-on on 2026-11-27 against the live services; the requests are reproduced so they can be re-run. Adapter: `ingest/src/nomotheca_ingest/countries/it/`.*

---

## 1. Framing: what we actually need to ingest

Italian fiscal parameters move through four channels, and only the first is comfortable:

1. **Amendments to the codified acts.** The IRPEF brackets and tax credits are *in* the income tax code (TUIR, D.P.R. 917/1986, art. 11, 12, 13, 15, 16), rewritten by each budget law. The assegno unico is in D.Lgs. 230/2021, the assegno di inclusione in D.L. 48/2023, NASpI in D.Lgs. 22/2015, ISEE in a D.P.C.M. (secondary legislation).
2. **The annual budget law (legge di bilancio).** One article of about 900 commi. Much of it never reaches a code: L. 207/2024 art. 1 comma 4 (the 7,1 / 5,3 / 4,8 per cento bonus for employees up to 20.000 euro) exists only there. It is cited «art. 1, comma 4», so the comma is the unit, not the article.
3. **One-year provisions outside the code.** The three IRPEF brackets of 2024 were set by D.Lgs. 216/2023 art. 1 «in luogo delle aliquote previste dall'articolo 11». The TUIR printed four brackets all through 2024 and only *quotes* the 2024 schedule in an update note.
4. **Administrative revaluation.** Amounts indexed each year are not re-legislated: D.Lgs. 230/2021 art. 4 still says «175 euro mensili», «come rivalutati ai sensi del comma 11». The applied amounts are in INPS circulars, which Normattiva does not hold (§2E).

What point-in-time retrieval must serve is the **dated version of an article**. Normattiva, the State's database of legislation as amended (Istituto Poligrafico e Zecca dello Stato), keeps every version of every article with its dates.

The anchor acts (all ingested, see §10):

| Act | Cited as | URN (`national_id`) | ELI id (Gazzetta date / codice redazionale) | Covers |
|---|---|---|---|---|
| D.P.R. 22 dicembre 1986, n. 917, Testo unico delle imposte sui redditi | **TUIR** | `urn:nir:stato:decreto.del.presidente.della.repubblica:1986-12-22;917` | `1986/12/31/086U0917` | IRPEF brackets (art. 11), tax credits (art. 12, 13, 15, 16) |
| D.Lgs. 29 dicembre 2021, n. 230 | D.Lgs. 230/2021 | `urn:nir:stato:decreto.legislativo:2021-12-29;230` | `2021/12/30/21G00252` | Assegno unico e universale (art. 4) |
| D.Lgs. 30 dicembre 2023, n. 216 | D.Lgs. 216/2023 | `urn:nir:stato:decreto.legislativo:2023-12-30;216` | `2023/12/30/23G00228` | The 2024 IRPEF brackets and 1.955 euro credit (art. 1) |
| D.L. 4 maggio 2023, n. 48 | D.L. 48/2023 | `urn:nir:stato:decreto.legge:2023-05-04;48` | `2023/05/04/23G00057` | Assegno di inclusione, supporto formazione e lavoro |
| D.L. 28 gennaio 2019, n. 4 | D.L. 4/2019 | `urn:nir:stato:decreto.legge:2019-01-28;4` | `2019/01/28/19G00008` | Reddito di cittadinanza (2022, 2023) |
| D.Lgs. 4 marzo 2015, n. 22 | D.Lgs. 22/2015 | `urn:nir:stato:decreto.legislativo:2015-03-04;22` | `2015/03/06/15G00036` | NASpI |
| D.P.C.M. 5 dicembre 2013, n. 159 | D.P.C.M. 159/2013 | `urn:nir:stato:decreto.del.presidente.del.consiglio.dei.ministri:2013-12-05;159` | `2014/01/24/14G00009` | ISEE; the equivalence scale is its allegato 1 |
| L. 30 dicembre 2024, n. 207 (budget law 2025) | L. 207/2024 | `urn:nir:stato:legge:2024-12-30;207` | `2024/12/31/24G00229` | Commi 2 to 9: brackets, credits, the employee bonus |
| The budget laws for 2022, 2023, 2024 and 2026 | L. 234/2021, L. 197/2022, L. 213/2023, L. 199/2025 | `urn:nir:stato:legge:2021-12-30;234`, `…:2022-12-29;197`, `…:2023-12-30;213`, `…:2025-12-30;199` | §10 | First 100 commi of each (§7, trap 1) |
| D.Lgs. 19 giugno 2026, n. 117, the income tax code from 2027 | **TUIR 2026** | `urn:nir:stato:decreto.legislativo:2026-06-19;117` | `2026/07/03/26G00131` | Replaces the TUIR on 1 January 2027; art. 11 keeps 23 / 33 / 43 per cento |

The same act has two identifiers and the adapter accepts both (§5).

## 2. Candidate sources, evaluated

### A. **Normattiva open-data API** ✔ the fetch source for text

Base `https://api.normattiva.it/t/normattiva.api/bff-opendata/v1/api/v1`. No key, no registration. Specification: `https://dati.normattiva.it/assets/come_fare_per/openapi-bff-opendata.json` (15 operations; its `servers` entry says `localhost:9090`, ignore it) and the guide `API_Normattiva_OpenData.pdf` in the same folder (82 pages, revision 10 of 10 March 2026).

What each call does, as observed (not as documented, the two differ):

| Call | Observed |
|---|---|
| `POST /atto/dettaglio-atto-urn` body `{"urn": "<urn>~art11!vig=2025-07-01"}` | **The one that matters.** One article as in force on that day, as HTML, with the first and last day of that version. Honours `~art11`, `~art16bis`, `:1~art1` (annex 1), `!vig=YYYY-MM-DD`, `@originale`. Refuses a comma (`~art1-com450`) with HTTP 400 code 1003. |
| `POST /atto/dettaglio-atto` body `{"dataGU": "1986-12-31", "codiceRedazionale": "086U0917", "idArticolo": 11, …}` | The article **in force today**, whatever is sent in `dataVigenza`, `versione` or `progressivo`: all three are ignored (tested alone and together). `tipoDettaglio: "multivigenza"` returns the *last* version instead. Not used. |
| `POST /ricerca/avanzata` body `{"denominazioneAtto": "DECRETO", "numeroProvvedimento": 154, "annoProvvedimento": 2023, "orderType": "recente", "paginazione": {"paginaCorrente": 1, "numeroElementiPerPagina": 10}}` | Finds an act by type, number and year: answers `dataGU`, `codiceRedazionale`, `giornoProvvedimento`, `meseProvvedimento`, `descrizioneAtto`. The lookup for a citation without a date (§6). |
| `POST /ricerca/semplice` body `{"testoRicerca": "…", "orderType": "recente", "paginazione": {…}}` | Full-text search, same answer shape. |
| `GET /tipologiche/denominazione-atto`, `/classe-provvedimento`, `/estensioni` | The 30 act types (`PLE` LEGGE, `PDL` DECRETO-LEGGE, `PLL` DECRETO LEGISLATIVO, `PPR` D.P.R., `PCM_DPC` D.P.C.M., `DCT` DECRETO …), three update classes, eight export formats. |
| `GET /collections/collection-predefinite`, `/collections/download/collection-preconfezionata?nome=…&formato=AKN&formatoRichiesta=O\|V\|M` | The bulk collections (§2D). |
| `POST /ricerca/aggiornati` (acts updated between two dates), the asynchronous search | Not called. The asynchronous search asks for an e-mail address. |

There is **no call that lists an act's articles**, and none that returns a whole act. That is why the tree comes from the act's page (§2B).

Error behaviour, all seen live:

- Unknown article: HTTP 404, body `{"message":"","code":null}`.
- URN the API does not accept: HTTP 400, `{"message":"urn assente o non valido, il formato minimo deve essere urn:nir:<emettitore>:<tipo atto>:<data provvedimento YYYY-MM-DD>;<numero provvedimento>","code":"1003"}`. The portal's own URN spellings fall here (§5).
- `{"message":"Errore generico della chiamata, riprovare più tardi","code":"1000"}` with HTTP 500. During probing, right after four refused URNs and one `dettaglio-atto` call with a `dataVigenza` of `20150701`, **every** `atto/*` call, valid ones included, answered this for about four minutes (14:53 to 14:57 UTC) while the search calls kept working. It looks like a circuit breaker; it is not an anti-bot page and needs nothing but patience. It did not happen again in the ingest runs, which send well-formed requests only. The fetcher backs off for up to four minutes (2, 5, 15, 30, 60, 120 s).
- The connection was reset twice during probing (`Connection reset by peer`). The fetcher retries it like a 5xx.
- No rate limit was met at one request every 0,6 s (§10 has the totals). The income tax code alone is 654 requests in eight and a half minutes.
- `dati.normattiva.it` (the open-data portal, a JavaScript application) answers some paths to a non-browser client with HTTP 409 «La pagina richiesta è stata bloccata dai sistemi di protezione del Poligrafico e Zecca dello Stato Italiano» (`/robots.txt`, `/assets/i18n/it.json`). Nothing the adapter needs is there; the specification and the guide under `/assets/come_fare_per/` are served.

### B. **The act's page on normattiva.it** ✔ for the article tree only

`GET https://www.normattiva.it/uri-res/N2Ls?<urn>` is Normattiva's permalink («Collegamento permanente»). It answers without a cookie, to the ingester's own User-Agent, and `robots.txt` allows it (`Allow: /`, only `/ricerca/` and `/mfr/ricerca/` are disallowed). The same page is served at `https://www.normattiva.it/eli/id/<YYYY>/<MM>/<DD>/<codice>/CONSOLIDATED` and at `/atto/caricaDettaglioAtto?atto.dataPubblicazioneGazzetta=<date>&atto.codiceRedazionale=<codice>`.

The page holds, in `<div id="albero">`, one link per article, each with the fields of the portal's own article call:

```html
<a href="" onclick="return showArticle('/atto/caricaArticolo?art.versione=26&art.idGruppo=1&art.flagTipoArticolo=0
  &art.codiceRedazionale=086U0917&art.idArticolo=11&art.idSottoArticolo=1&art.idSottoArticolo1=10
  &art.dataPubblicazioneGazzetta=1986-12-31&art.progressivo=0&', this);" class="numero_articolo">11</a>
```

What the adapter reads from it: the label (`11`, `16 ter`, `1 (commi 101-200)`), `flagTipoArticolo` (0 an article, 1…n the annex of that ordinal, -1 the approving decree's own article), `progressivo` (the page of a long article), the headings between links (`TITOLO I … Capo I …`), and from the rest of the page the act's type, date and number (`<title>`) and its Gazzetta date and codice redazionale. An article's older versions are listed too (`<li class="agg-…">`, labels `orig.`, `agg.1`): skipped, the chain is read from the API by date.

No legal text is taken from the page.

### C. The portal's other endpoints ✘ session-bound (the fallback, described, not built)

`/atto/caricaArticolo?…` (one article version as an HTML fragment), `/esporta/attoCompleto?…` (the whole act) and `/do/atto/caricaAKN?…` (Akoma Ntoso) answer only inside a browser session:

- without the cookies the act's page sets (`JSESSIONID`, `NCC`, `TS01fe1dc7`), `caricaArticolo` answers HTTP 500 «Errore! Sessione scaduta» and `attoCompleto` answers **HTTP 200** with a page titled «Normattiva - Errore»;
- with them (an HTTP client that keeps cookies, act page first), `caricaArticolo?art.versione=33&…&art.progressivo=5` returned commi 401 to 500 of L. 207/2024 art. 1, headed «Testo in vigore dal: 1-1-2027» and with the same `bodyTesto` markup as the API.

That route is the only one found to commi beyond the hundredth of a long article at a past date (§7 trap 1, §9 open point 1). It is not used: it is the portal's interface, not its published API.

### D. Bulk collections ✘ whole acts, no article dates

23 collections (Codici 40 acts, Testi Unici 257, Leggi finanziarie e di bilancio 58, Decreti Legislativi 2.939, DPCM 363, Regolamenti ministeriali 2.080, DL e leggi di conversione 7.447, DPR 47.762 …), each in three forms: O originale, V vigente, M multivigente. The download is a 302 to a one-time URL.

The multivigente form was the hope: one file per act with every version of every article. **It is not that.** «Atti di attuazione Regolamenti UE», M, AKN (1,6 MB, 39 acts, 68 files) unpacks to one folder per act and one **whole-act file per version of the act**:

```
DECRETO LEGISLATIVO_20211108_210/2021-12-11_21G00233_ORIGINALE_V0.xml
DECRETO LEGISLATIVO_20211108_210/2021-12-11_21G00233_VIGENZA_2022-01-01_V1.xml
…
DECRETO LEGISLATIVO_20211108_210/2021-12-11_21G00233_VIGENZA_2026-08-15_V11.xml
```

Each is Akoma Ntoso 3.0 `<act name="monovigente">` with `<article eId="art_1">`, `<paragraph eId="art_1__para_1">`, `<ins>` around amended text and a `<lifecycle>` of amendment dates, but **no validity date on any article**. The income tax code would be 250 files of 3 MB, and which articles changed between two of them would have to be found by comparing text. The article API gives the dates directly, so bulk is not used. Two more reasons: the files are written in batches (dates inside that zip: 13 Nov 2025, 12 Feb, 7 Jul and 5 Aug 2026, while the listing says «created 2026-11-27»), and a scout ingesting one act cannot download a collection.

### E. Outside Normattiva (recorded, nothing built)

- **Gazzetta Ufficiale** (`gazzettaufficiale.it/eli/id/2024/12/31/24G00229/sg`): the same ELI id as Normattiva for the acts both hold, and the only place for what Normattiva does not hold: unnumbered ministerial decrees (the yearly pension revaluation decree), communications. The adapter's `UrlSource` deliberately does **not** claim that domain, so a reviewer can still contribute such a document.
- **INPS circulars and messages** (`inps.it`): where the Country Report takes most benefit amounts and contribution parameters from («INPS circular letters 135/2022, 1/2024, 23/2025», «25/2022, 12/2023, 24/2024»). Guidance, to be contributed as documents (kind `circolare`, `messaggio`).
- **Agenzia delle Entrate** circulars and provvedimenti (`agenziaentrate.gov.it`): tax guidance.
- **Regional and municipal acts**: the regional and municipal IRPEF surcharges and IMU rates are set by each region and municipality. Normattiva holds State acts only.

## 3. One real payload

`POST …/atto/dettaglio-atto-urn` with `{"urn":"urn:nir:stato:decreto.del.presidente.della.repubblica:1986-12-22;917~art11!vig=2026-01-01"}`:

```json
{"code": null, "message": null, "success": true,
 "data": {"lista": null, "message": "ricerca effettuata con successo",
  "atto": {
   "titolo": "DECRETO DEL PRESIDENTE DELLA REPUBBLICA 22 dicembre 1986, n. 917",
   "sottoTitolo": "Approvazione del testo unico delle imposte sui redditi.\n",
   "tipoProvvedimentoDescrizione": "DECRETO DEL PRESIDENTE DELLA REPUBBLICA", "tipoProvvedimentoCodice": "PPR",
   "annoProvvedimento": 1986, "meseProvvedimento": 12, "giornoProvvedimento": 22, "numeroProvvedimento": 917,
   "annoGU": 1986, "meseGU": 12, "giornoGU": 31, "numeroGU": 302, "tipoSupplementoCode": "SO", "numeroSupplemento": 126,
   "articoloDataInizioVigenza": "20260101", "articoloDataFineVigenza": "20261231",
   "articoloHtml": "<div class=\"bodyTesto\">…</div>"}}}
```

`articoloHtml` (6,5 kB here):

```html
<h2 class="article-num-akn" id="art_11">Art. 11</h2>
<div class="article-heading-akn">(Determinazione dell'imposta)</div>
<div class="art-commi-div-akn">
  <div class="art-comma-div-akn"><div>
    <div class="pointedList-first-akn"><span class="comma-num-akn">1. </span>L'imposta lorda &egrave; determinata … per scaglioni di reddito: <br></div>
    <div class="pointedList-rest-akn">a) fino a 28.000 euro, 23 per cento; <br></div>
    <div class="pointedList-rest-akn">b) oltre 28.000 euro e fino a 50.000 euro,
      <div class="ins-akn" eId="ins_1">((33 per cento))</div> ; <br></div>
    …
  <div class="art-comma-div-akn"><span class="comma-num-akn">2. </span><span class="art_text_in_comma">Se alla formazione …</span></div>
</div>
<div class="art_aggiornamento-akn">
  <div class="art_aggiornamento_separator-akn">-------------</div>
  <div class="art_aggiornamento_title-akn">AGGIORNAMENTO (229)</div>
  <div class="art_aggiornamento_testo-akn">Il D.Lgs. 30 dicembre 2023, n. 216 ha disposto (con l'art. 1, comma 1) che "Per l'anno 2024, …".</div>
</div>
```

What the parser makes of it (`render.py`):

- **One line per comma, per lettered point and per table row** (`<table class="table-formatted-akn">` → `core.text.pipe_rows`), so a rate stays on the line of its bracket.
- **`((…))` markers are removed.** Normattiva prints the words an amendment inserted between double parentheses. They are editorial, and a proposal's extract must match the stored text character for character: a model quoting «oltre 28.000 euro e fino a 50.000 euro, 33 per cento;» would fail against `((33 per cento)) ;`. So `TextIR.content` holds the sentence as the law reads, and the API's HTML, markers included, stays in `content_html`. A marked note reference keeps its own parentheses (`((4))` → «(4)»). `<div class="ins-akn">` is inline despite the tag: treating it as a block cut the sentence in two.
- **Update notes stay**, under their own heading line «AGGIORNAMENTO (229)», without the dashed rule. They are Italy's application notes: «si applica a decorrere dal periodo d'imposta in corso al 31 dicembre 2007», and the whole 2024 bracket schedule.
- **Dropped:** the act's preamble, which the API attaches to article 1 (`preamble-*`, `formula-introduttiva`), and the Gazzetta's reading notes (`note-akn`, «al solo fine di facilitare la lettura»).
- **A repealed article** reads «ARTICOLO ABROGATO DAL D.LGS. …» in capitals (sometimes marked `art_abrogato-akn`, so the parser also recognises a body that is all capitals and says ABROGATO or SOPPRESSO): kept as a version with status `repealed`, since it says which act repealed it. A repealed comma inside a living article («2. COMMA ABROGATO DALLA L. 27 DICEMBRE 2013, N. 147.») is just text.

## 4. Point-in-time mechanics

Normattiva versions the **article**. The API answers with the version in force on the day asked and that version's own first and last day:

| Field | Meaning | Maps to |
|---|---|---|
| `articoloDataInizioVigenza` `20250101` | first day in force | `lower(validity)` |
| `articoloDataFineVigenza` `20251231` | last day in force, **inclusive** | `upper(validity)` = that day + 1 |
| `articoloDataFineVigenza` `99999999` | no end | `valid_to = NULL` |
| `articoloDataInizioVigenza` `0` | the article did not exist yet on the day asked («Art. 16 ter NON ANCORA ESISTENTE O VIGENTE»); the end date is the eve of its first version | not a version |

So an article's whole chain is read by **walking**: ask for `WINDOW_START` (1 January 2022), then for the day after each answer's last day, until an answer has no end. Every version in the window is loaded with its legal dates; nothing is sampled and no sampling date ever becomes a validity. Versions that ended before 2022 are not fetched.

The proof on the income tax code, art. 11, exactly as loaded (six requests):

| `valid_from` | `valid_to` | Text |
|---|---|---|
| 2022-01-01 | 2023-12-31 | four brackets: 15.000 / 23, 28.000 / 25, 50.000 / 35, above 43 per cento |
| 2023-12-31 | 2024-08-10 | same text, plus update note (229) quoting the 2024 schedule of D.Lgs. 216/2023 |
| 2024-08-10 | 2025-01-01 | same text, plus update note (233) |
| 2025-01-01 | 2026-01-01 | three brackets: 28.000 / 23, 50.000 / 35, above 43 per cento |
| 2026-01-01 | 2027-01-01 | «oltre 28.000 euro e fino a 50.000 euro, 33 per cento» |
| 2027-01-01 | (open) | «PROVVEDIMENTO ABROGATO DAL D.LGS. 19 GIUGNO 2026, N. 117», status `repealed` |

Six versions, contiguous, none overlapping. The act has 249 amendment dates (the earlier survey's count, from its `<lifecycle>`); sampling whole-act states at eleven policy dates would have produced eleven copies of every article, changed or not, each dated by the sample.

Validity is **vigenza** (in force), not application. A version that entered into force on 31 December 2023 and applies to the 2024 tax year starts on 31 December 2023; the tax year is in its text and its notes.

## 5. Identifier scheme

| Identifier | Example | Where it appears |
|---|---|---|
| **URN:NIR** | `urn:nir:stato:legge:2024-12-30;207` | Normattiva permalinks, every cross-reference inside the texts |
| **ELI id** = Gazzetta date + codice redazionale | `2024/12/31/24G00229` | `normattiva.it/eli/id/…`, `gazzettaufficiale.it/eli/id/…`, `caricaDettaglioAtto?…` |

`instruments.national_id` is the **URN in the form the API accepts**: authority `stato`, the type spelled out as Normattiva names it, lower case, dots for spaces and hyphens: `decreto.legge`, `decreto.legislativo`, `decreto.del.presidente.della.repubblica`, `decreto.del.presidente.del.consiglio.dei.ministri`, and plain `decreto` for a ministerial regulation (`urn:nir:stato:decreto:2023-08-30;154`, whichever ministry). The numbered acts share one yearly sequence across types, so type, date and number name one act.

Two traps:

- **The portal spells URNs differently.** Its own links use `urn:nir:presidente.repubblica:decreto:1986-12-22;917` and `urn:nir:presidente.consiglio:decreto:…`. The permalink resolver accepts those, the API refuses them (code 1003). The adapter reads the act's type from the page title and builds the API's form (`parser.canonical_urn`), so either spelling ends up as one instrument.
- **A URN can name two documents.** A budget law is republished three weeks later «corredato delle relative note» (L. 207/2024: `24G00229` on 31 December 2024, `25A00110` on 20 January 2025). The API then answers with `data.lista` instead of `data.atto`. The act is the entry with the expected Gazzetta date, else the one whose subtitle does not start with «Ripubblicazione» (`parser.select_document`).

`cli instrument it <id>` accepts:

| Form | Example | Does |
|---|---|---|
| URN of an act | `'urn:nir:stato:legge:2024-12-30;207'` | page → tree → every article and annex |
| URN of an article or annex | `'…;917~art11'`, `'…;159:1~art1'` | that article's chain only, no page |
| ELI id | `2024/12/31/24G00229` | same as the act URN |
| any of them inside a URL, with `!vig=…` or `-com4` | `https://www.normattiva.it/uri-res/N2Ls?…~art1-com4!vig=2025-07-01` | normalised; the suffixes are dropped |

Quote the URN in a shell: it contains `;`.

Unit ids: `<urn>~art11`, `<urn>~art16bis`, `<urn>:1~art1`, `<urn>~art1-com4` (Normattiva's own URN grammar). Versions: `<unit id>@YYYYMMDD` (the first day in force) as `source_version_id`. The ELI (`https://www.normattiva.it/eli/id/<eli id>/CONSOLIDATED`) and the ELI id (`metadata.eli_id`) are stored when the codice redazionale is known, which it is whenever the act was ingested through its page.

## 6. Design

**Resolve** (`resolver.py`), no network: a URN; a known act's name (`KNOWN_ACTS`: «TUIR art. 11»); or a citation carrying the act's date («legge 30 dicembre 2024, n. 207»), since the URN is type + date + number. A citation naming an article resolves to that article alone. A short form without a date («D.Lgs. 81/2015») cannot be turned into a URN: the error names the `ricerca/avanzata` request that finds the date.

**Fetch** (`fetcher.py`):

1. The act: `GET /uri-res/N2Ls?<urn>` (or `/eli/id/<id>/CONSOLIDATED`), archived as it came.
2. Each article: the walk of §4 over `POST /atto/dettaglio-atto-urn`. `SnapshotClient` only does GET, so the POSTs are made in the fetcher (httpx, the ingester's User-Agent) and the answers of one article are archived **as one JSON bundle** with `http.archive`, under the URL `…/atto/dettaglio-atto-urn?urn=<urn>~art11`:

   ```json
   {"urn": "…;917~art11", "endpoint": "…/atto/dettaglio-atto-urn", "window_start": "2022-01-01",
    "responses": [{"urn": "…;917~art11!vig=2022-01-01", "status": 200, "body": {…}}, …]}
   ```

   One snapshot per article keeps the income tax code at 236 work items (the pipeline stops at 500) and lets `reparse` replay any article from the archive: everything the request needs is the `SourceRef` (the id, plus `data_gu`, `ordinal`, `containers`, `pages` from the tree).
3. Politeness, in the fetcher: one request at a time, 0,6 s apart over both hosts, back-off 2, 5, 15, 30, 60, 120 s on 429/5xx and on a dropped connection.

**Parse** (`parser.py`; the HTML is flattened by `render.py`), pure:

- **One unit per article**: «TUIR art. 11», path `art_11`; «TUIR art. 16-ter», path `art_16_ter`. Acts outside `KNOWN_ACTS` are cited the Italian way, abbreviated type, number, year: «D.Lgs. 230/2021 art. 4», «D.P.C.M. 159/2013 allegato 1».
- **Annexes are units** («D.P.C.M. 159/2013 allegato 1», path `all_1`). A budget law's accounts («Stati di previsione», «Quadri generali riassuntivi») are not fetched, and an annex over 120.000 characters is dropped.
- **A long article is one unit per comma.** Normattiva pages an article of more than 100 commi; the parser recognises it by the presence of comma 100. The article becomes a container («L. 207/2024 art. 1») and each comma a unit («L. 207/2024 art. 1, comma 4», path `art_1.com_4`). The API dates the article, and a budget law's article 1 gets a new version whenever any comma changes (33 versions in two years for L. 207/2024). A comma's own version runs over every consecutive article version in which its text is the same, so an untouched comma has one version, not thirty-three, and a changed one starts on the first day of the article version that changed it. An update note travels with the comma that refers to it.

**Scale.** The income tax code: 1 page + 235 article chains, 654 requests, 5,3 MB, eight and a half minutes. D.Lgs. 230/2021: 19 chains, 36 requests, 23 seconds. A budget law: about 30 chains, 80 to 120 requests, most of them the versions of article 1.

## 7. Traps and limits found in the live data

1. **The API serves only the first 100 commi of a long article.** `~art1!vig=…` on a budget law returns commi 1 to 100; there is no URN for a comma and `progressivo` is ignored (§2A). Commi 101 onwards are **not ingested**. The container unit says so (`metadata: paged_article, pages: 10, commi_held: "1-100", truncated: true`). For L. 207/2024 the first page holds the tax measures (commi 2 to 9); for L. 197/2022 the contribution relief is comma 281 and is out of reach (open point 1).
2. **Tables published as pictures.** The assegno unico's «tabella 1» and tables A to D are «Parte di provvedimento in formato grafico» (D.Lgs. 230/2021): the unit holds that sentence and nothing else. The graduated amounts between 15.000 and 40.000 euro of ISEE are not text anywhere in Normattiva.
3. **A one-year rule shows in two places.** The 2024 brackets are the text of D.Lgs. 216/2023 art. 1 and, quoted, an update note of TUIR art. 11, whose own comma 1 still said four brackets. Both are loaded; a reader of art. 11 alone must read the note.
4. **A code can be an annex of the decree that approves it.** Two shapes exist. The 1986 income tax code is filed as the decree's articles (`flagTipoArticolo=0`), beside the decree's own «Art. 1» (`flagTipoArticolo=-1`): one URN article number, two articles, and the API serves the code's; the decree's tree entry is dropped. The 2026 code (D.Lgs. 117/2026) is filed as **annex 1**, its 378 articles being parts of the annex (`…;117:1~art11`, tree labels «art. 11») and its own annexes further parts (`…;117:1~art381` = «Allegato D»). An annex part that opens on an article number is loaded as an article, cited by the code's label in `KNOWN_ACTS` («TUIR 2026 art. 11») or by the annex ordinal («D.Lgs. 7/2030 allegato 1 art. 11»), never by the name the tree gives the annex, which a direct fetch of one article does not know.
5. **Some annexes answer 404 by URN.** All seven text annexes of L. 207/2024 (`…;207:1~art1` to `:7~art1`) do, while those of D.P.C.M. 159/2013 and D.Lgs. 230/2021 answer. They are budget tables; the miss is recorded (`metadata.not_found`) and does not fail the act. `dettaglio-atto` with `flagTipoArticolo` reaches them in their current version only.
6. **`dettaglio-atto` looks like the right call and is not** (§2A).
7. **The API can go silent for minutes** and answers HTTP 500 while it does (§2A).
8. **The portal answers errors with HTTP 200.** An unknown act gives a page titled «Normattiva - Errore»; the parser refuses it rather than report an act with no articles.
9. **A URN shared by a law and its republication** (§5): besides the selection, the republication's 200 kB of notes came back with each of the article's 33 versions. The fetcher keeps the act's own entry and the name of what it dropped (`documenti_omessi`).
10. **A whole code can be repealed at once.** From 1 January 2027 all 235 articles of the TUIR read «PROVVEDIMENTO ABROGATO DAL D.LGS. 19 GIUGNO 2026, N. 117». The corpus holds those versions, status `repealed`.
11. **In force is not yet applicable.** The 2026 code is *vigente* from 4 July 2026, the day after its publication, and its art. 377 says «Le disposizioni del presente testo unico si applicano a decorrere dal 1° gennaio 2027». Between those two dates a point-in-time query returns **both** codes as in force: «TUIR art. 11» and «TUIR 2026 art. 11» (the same rates in 2026, as it happens). The validity stored is the source's; which code applies to a tax year is in art. 377, a text the workflow has to read. The same holds for any act with a deferred application date.

## 8. Canary, licence

**Canary** (`resolver.canary_facts`, one fact per system year, each read back from the loaded corpus):

| Year | Citation | Latest version must start on or after | Words |
|---|---|---|---|
| 2022 | TUIR art. 11 | 2022-01-01 | «fino a 15.000 euro, 23 per cento» … «25 per cento» … «35 per cento» … «43 per cento» |
| 2023 | D.Lgs. 230/2021 art. 4 | 2023-01-01 | «A decorrere dal 1° gennaio 2023, per ciascun figlio di età inferiore a un anno» |
| 2024 | D.Lgs. 216/2023 art. 1 | 2023-12-31 | «Per l'anno 2024 … fino a 28.000 euro, 23 per cento … 35 per cento … 43 per cento» |
| 2025 | TUIR art. 11 | 2025-01-01 | «fino a 28.000 euro, 23 per cento; oltre 28.000 euro e fino a 50.000 euro, 35 per cento» |
| 2026 | TUIR art. 11 | 2026-01-01 | «oltre 28.000 euro e fino a 50.000 euro, 33 per cento» |

The Country Report (Y16 §2.2) states the 2024 and 2025 change only as «three income classes and tax rates (i.e. 23%, 35%, 43%)»; the thresholds above are the statute's. The amending commi are in the corpus too: L. 207/2024 art. 1 comma 2 (the 2025 brackets, «1.880 euro» → «1.955 euro») and L. 199/2025 art. 1 comma 3 («35 per cento» → «33 per cento»).

The point-in-time query that proves it:

```sql
SELECT d::date AS as_of, lower(v.validity) AS version_from,
       substring(t.content from 'a\) fino a [0-9.]+ euro, [0-9]+ per cento;') AS first_bracket,
       substring(t.content from 'b\) oltre [^;\n]+') AS second_bracket
FROM (VALUES ('2022-07-01'),('2023-07-01'),('2024-07-01'),('2025-07-01'),('2026-07-01')) AS dates(d)
JOIN legal_units u ON u.citation = 'TUIR art. 11'
JOIN legal_unit_versions v ON v.legal_unit_id = u.id AND v.validity @> d::date
JOIN unit_texts t ON t.version_id = v.id ORDER BY 1;
```

```
   as_of    | version_from |            first_bracket             |                     second_bracket
 2022-07-01 | 2022-01-01   | a) fino a 15.000 euro, 23 per cento; | b) oltre 15.000 euro e fino a 28.000 euro, 25 per cento
 2023-07-01 | 2022-01-01   | a) fino a 15.000 euro, 23 per cento; | b) oltre 15.000 euro e fino a 28.000 euro, 25 per cento
 2024-07-01 | 2023-12-31   | a) fino a 15.000 euro, 23 per cento; | b) oltre 15.000 euro e fino a 28.000 euro, 25 per cento
 2025-07-01 | 2025-01-01   | a) fino a 28.000 euro, 23 per cento; | b) oltre 28.000 euro e fino a 50.000 euro, 35 per cento
 2026-07-01 | 2026-01-01   | a) fino a 28.000 euro, 23 per cento; | b) oltre 28.000 euro e fino a 50.000 euro, 33 per cento
```

The 2024 row is trap 3: the code's own text, correct as text, wrong as the 2024 schedule.

**Licence.** The open-data portal states (read on 2026-11-27 from the page text inside its script bundle `main.*.js`; the portal is a JavaScript application): «a decorrere dal 1° gennaio 2026 sarà possibile scaricare e utilizzare con licenza “Creative Commons CC BY 4.0” e medesima paternità i dati inerenti a tutti gli atti normativi pubblicati sul portale Normattiva in versione: originaria; vigente ad una qualsiasi data (anche detti in point-in-time); multi-vigente». Before that: CC BY-NC 4.0 during the experimental phase, CC BY 4.0 from 1 July 2025 for a subset. The link is `https://creativecommons.org/licenses/by/4.0/`.

Attribution duty (CC BY 4.0): name the source, link the licence, say that the material was changed. Proposed line wherever the texts are redistributed: «Fonte: Normattiva, Istituto Poligrafico e Zecca dello Stato S.p.A., CC BY 4.0; testo rielaborato (marcatori di modifica rimossi)». The stored text *is* changed (markers removed, HTML flattened), which the licence requires us to say; the unchanged HTML is in `unit_texts.content_html` and the unchanged answers in `fetch_snapshots`. Not verified: the exact attribution wording the portal asks for («medesima paternità» refers to a wording on its «Licenza d'uso» page, which was not read), and whether the act pages of normattiva.it, used for the tree only, fall under the same licence. The API guide itself is marked «proprietà dell'Istituto Poligrafico e Zecca dello Stato … vietate copie»: that is the guide, not the data.

Italian consolidated texts are informational: only the Gazzetta Ufficiale's text is authentic («Restano invariati il valore e l'efficacia degli atti legislativi qui trascritti»). They are loaded as `authenticity='authentic'` like the other countries' consolidations; the distinction is noted here, not modelled.

## 9. Open points

1. **Commi beyond the hundredth** (trap 1). Two routes, neither built:
   - the portal's `caricaArticolo` inside a session (§2C): exact, dated, one request per version and page. For L. 207/2024 art. 1 that is 33 versions × 9 pages ≈ 300 requests of 110 kB; sampling the versions in force at the policy dates (1 January and 1 July, the Dutch way) would cut it to about 50, at the price of approximate dates for commi that changed between samples. It is the portal's interface, not its API: a decision for the project, not for the adapter.
   - the bulk collection «Leggi finanziarie e di bilancio» (58 acts) in the O form: every budget law as published, whole, through the documented API. One version per comma from its entry into force, with later amendments unknown (`amendment_note.as_published`, as for Spain's unconsolidated orders). Needs an Akoma Ntoso parser and a local copy of the zip.
   Until then: a budget-law comma above 100 is a corpus gap, and its parameters cannot be answered from the corpus.
2. **Short citations without a date** («D.Lgs. 81/2015») resolve for `KNOWN_ACTS` only. The resolver could call `ricerca/avanzata` itself (one POST, tested by hand) instead of naming it in the error.
3. **INPS circulars** (§2E) are the stated source of most benefit amounts in the Country Report. They are contributed documents today. A scout `GUIDANCE_PUBLISHERS` entry for inps.it needs the URL shape of a circular verified first (not done).
4. **Tables as pictures** (trap 2): the assegno unico table is not recoverable from Normattiva. The Gazzetta PDF has it.
5. **Acts with two series of articles** (trap 4, first shape): only the approved text's articles are reachable by URN. Not a problem for the TUIR; unverified for the codes of the 1940s (Codice civile and its «Disposizioni sulla legge in generale»).
6. **Window.** Versions that ended before 1 January 2022 are not fetched (`parser.WINDOW_START`); widening it is one constant and a refetch.
7. **Freshness.** `POST /ricerca/aggiornati` (acts changed between two dates) is the documented way to learn what to refetch; not called yet. A refetch of an act is idempotent: versions are keyed `<unit>@<first day>`, and a version that has since ended is closed by the loader.
8. **Rate limits.** None published, none met (§2A). The four-minute silence after malformed requests is the only limit observed; the adapter sends none.
9. **Regional and municipal rates** (regional and municipal IRPEF surcharges, IMU) are outside Normattiva: no act to cite in this corpus.
10. **Long acts.** The pipeline loads after the last fetch and stops at 500 work items. The 2026 code is 389; an act of 500 articles or more (the Codice civile) needs `--max-items`. A run that dies half-way leaves its snapshots and no units: `cli reparse IT --url-like '%<urn>%'` loads what was archived, and the missing articles can then be ingested one by one (`…~artN`). A way to skip chains already archived would belong in core.

## 10. Status (2026-11-27)

The adapter (`countries/it/`: `adapter.py`, `fetcher.py`, `parser.py`, `render.py`, `resolver.py`) and its tests (`tests/test_it_parser.py`, `tests/test_it_fetcher.py`, inline excerpts of real payloads, no network) are written. Loaded in the local database, from the 2022 window start on:

| Act | Cited as | ELI id | Units | Dated versions | Chunks |
|---|---|---|---|---|---|
| D.P.R. 917/1986, income tax code | TUIR | `1986/12/31/086U0917` | 235 | 643 | 907 |
| D.P.C.M. 159/2013, ISEE (secondary legislation) | D.P.C.M. 159/2013 | `2014/01/24/14G00009` | 18 (15 articles, 3 annexes) | 30 | 40 |
| D.Lgs. 22/2015, NASpI | D.Lgs. 22/2015 | `2015/03/06/15G00036` | 19 | 23 | 25 |
| D.L. 4/2019, reddito di cittadinanza | D.L. 4/2019 | `2019/01/28/19G00008` | 45 | 96 | 154 |
| D.Lgs. 230/2021, assegno unico | D.Lgs. 230/2021 | `2021/12/30/21G00252` | 19 (5 of them tables as pictures) | 34 | 36 |
| L. 234/2021, budget law 2022 | L. 234/2021 | `2021/12/31/21G00256` | 124 | 175 | 185 |
| L. 197/2022, budget law 2023 | L. 197/2022 | `2022/12/29/22G00211` | 121 | 145 | 152 |
| D.L. 48/2023, assegno di inclusione | D.L. 48/2023 | `2023/05/04/23G00057` | 54 | 116 | 150 |
| D.Lgs. 216/2023, IRPEF 2024 | D.Lgs. 216/2023 | `2023/12/30/23G00228` | 8 | 12 | 12 |
| L. 213/2023, budget law 2024 | L. 213/2023 | `2023/12/30/23G00223` | 121 | 145 | 152 |
| L. 207/2024, budget law 2025 | L. 207/2024 | `2024/12/31/24G00229` | 122 | 154 | 161 |
| L. 199/2025, budget law 2026 | L. 199/2025 | `2025/12/30/25G00212` | 120 | 141 | 147 |
| D.Lgs. 117/2026, income tax code from 2027 | TUIR 2026 | `2026/07/03/26G00131` | 388 (the decree's article, 378 articles of the code, 9 annexes) | 462 | 597 |
| **Total** | 13 instruments | | **1.399** (5 of them budget-law containers) | **2.176** | **2.718** |

Reading the table:

- **Budget laws**: about 100 of the units are the commi 1 to 100 of article 1, 20 the articles 2 to 21 (approval of the ministries' budgets). Article 1 itself is a container with no text. L. 207/2024 art. 1 has 33 versions; its 102 commi have 134 between them.
- **TUIR**: 248 of the 643 versions are repeal notices, 235 of them the one of 1 January 2027.
- **Checks run**: no overlap anywhere and one gap in 2.176 versions (782 have a successor; 781 end on the day the successor starts; L. 234/2021 art. 1 comma 43-bis did not exist between 29 March and 14 April 2022, which is the law's history, not a hole); the point-in-time query of §8; `chunks.context_header` reads «DECRETO DEL PRESIDENTE DELLA REPUBBLICA 22 dicembre 1986, n. 917. Approvazione del testo unico delle imposte sui redditi. > TUIR art. 11 (vig. 2026-01-01)»; `cli reparse IT` replays the whole archive with no fetch (966 snapshots, 39 seconds; the only texts it counts as changed belong to the two articles archived twice, once on their own and once with their act: the count follows the snapshot, the text is the same); `cli citation it 'TUIR art. 11' 2025-07-01` resolves, fetches the six versions and changes nothing.
- **Volume**: 13 act pages (3,9 MB) and 954 article bundles holding 2.367 API answers (71 MB). Budget-law bundles fetched before the republication was dropped (trap 9) are 7 to 15 MB each.

Commands, from `Nomotheca-RAG/ingest` (quote the URN: it contains `;`):

```sh
DB=postgresql://jrc:jrc@localhost:5434/legislation
for urn in \
  'urn:nir:stato:decreto.del.presidente.della.repubblica:1986-12-22;917' \
  'urn:nir:stato:decreto.legislativo:2021-12-29;230' \
  'urn:nir:stato:decreto.legislativo:2023-12-30;216' \
  'urn:nir:stato:decreto.legge:2023-05-04;48' \
  'urn:nir:stato:decreto.legge:2019-01-28;4' \
  'urn:nir:stato:decreto.legislativo:2015-03-04;22' \
  'urn:nir:stato:decreto.del.presidente.del.consiglio.dei.ministri:2013-12-05;159' \
  'urn:nir:stato:legge:2021-12-30;234' 'urn:nir:stato:legge:2022-12-29;197' \
  'urn:nir:stato:legge:2023-12-30;213' 'urn:nir:stato:legge:2024-12-30;207' \
  'urn:nir:stato:legge:2025-12-30;199' \
  'urn:nir:stato:decreto.legislativo:2026-06-19;117'; do
  uv run python -m nomotheca_ingest.cli instrument it "$urn" -d "$DB" 2>&1 | tail -3
done

# one article, by URN or by citation
uv run python -m nomotheca_ingest.cli instrument it 'urn:nir:stato:decreto.del.presidente.della.repubblica:1986-12-22;917~art13' -d "$DB"
uv run python -m nomotheca_ingest.cli citation it 'TUIR art. 11' 2025-07-01 -d "$DB"

# after a parser change: replay the archive, no fetch
uv run python -m nomotheca_ingest.cli reparse IT -d "$DB"
```

Not run: Country Report ingest, embeddings, translation.
