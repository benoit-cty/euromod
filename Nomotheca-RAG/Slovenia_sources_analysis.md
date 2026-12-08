# Harvesting Legislation — Source Strategy (SI)

*Companion to [`12_ingestion-architecture.md`](12_ingestion-architecture.md), [`Lithuania_sources_analysis.md`](Lithuania_sources_analysis.md) and [`France_sources_analysis.md`](France_sources_analysis.md). Question: where does an SI adapter get legal text from, for **resolve** (citation + date → exact version id) and **fetch** (version id → raw content)? Findings below were probed live on 2026-11-27 unless marked ⚠️. Status: source analysis only — no adapter yet, no SI parameter export in `extracted_parameters/enriched/` yet.*

---

## 1. Framing: what we actually need to ingest

Slovenian fiscal parameters move through four channels:

1. **Amendments to the substantive acts.** The PIT act is the *Zakon o dohodnini* (**ZDoh-2**, Uradni list RS 117/06), amended ~40 times (ZDoh-2A … ZDoh-2AA…, plus acts amending it in passing, e.g. ZINR 40/25).
2. **An annual indexation rule for the PIT amounts.** Art. 122 ZDoh-2 holds a *base* schedule (first bracket 8 500 €). The amounts actually applied each year (brackets, general and special allowances) are set by a ministerial *pravilnik*, re-issued every December: *Pravilnik o določitvi usklajenih zneskov olajšav, enačbe za določitev olajšave in lestvice za odmero dohodnine za leto YYYY*. For 2025: Uradni list RS 108/2024, SOP `2024-01-3439`, first bracket **9 210,26 €**, matching the EUROMOD Country Report's "Tax schedule, 2025" (CR Y16 table). **This is the SI "art. 197 equivalent"**: the values EUROMOD holds live in a yearly secondary act, not in the consolidated law. The same is true of the March indexation of social amounts (+4.2 % 2024, +1.9 % 2025; CR §"Main policy changes").
3. **New contribution acts.** For example the long-term care contribution of the *Zakon o dolgotrajni oskrbi* (**ZDOsk-1**, UL RS 84/23, 112/24): 1 % employee + 1 % employer + 2 % pensioners, **from 1 July 2025**.
4. **Per-article application notes inside the consolidation.** The consolidation itself says when a changed article applies, in tax years: `Opomba: se uporablja za davčna leta, ki se začnejo od vključno 1. januarja 2025`. This is the signal the system-year logic needs. Keep it per unit (see §3).

What retrieval must serve is the **dated consolidated version** of an act. In Slovenia that is the *neuradno prečiščeno besedilo* (**NPB**, unofficial consolidated text), prepared by the competent ministry (the Government Office for Legislation, SVZ, for secondary acts) after every amendment, and published on PISRS. NPBs are numbered (`NPB36`) and dated (`Datum začetka uporabe`). The *official* consolidation (UPB, *uradno prečiščeno besedilo*) is rare and only appears in Uradni list.

**Identifiers.** Three coexist, and all three must be recorded on each snapshot:

| Id | Example | Where |
|---|---|---|
| PISRS **zunanji ID** (act) | `ZAKO4697` (ZDoh-2), `PRAV…`, `URED…`, `ODLO…` | PISRS URLs (`pregledPredpisa?id=ZAKO4697`), NPB filenames |
| **SOP** number (publication) | `2006-01-5013` (ZDoh-2), `2024-01-3439` (pravilnik 2025) | Uradni list URLs (`/vsebina/2024-01-3439`); the **ELI natural identifier** (`pisrs.si/eli/{type}/{sop}/…`) |
| NPB **file id** (one version, one format) | `358727637` (ZDoh-2 NPB36, HTML), `358727643` (same, PDF) | `pisrs.si/api/datoteke/integracije/{id}`. Opaque and non-derivable |

## 2. Candidate sources, evaluated

### A. PISRS web app and its internal API ✘ not usable

`https://pisrs.si` (*Pravno-informacijski sistem RS*, relaunched March 2024) is an Angular single-page app. Every route, `/pregledPredpisa?id=…`, `/pregledNpb?…` and `/eli/…` included, returns the same 11.8 KB shell. ELI content negotiation (`Accept: application/rdf+xml|text/turtle|application/ld+json`) returns that shell too, so **ELI is not machine-served** (EUR-Lex's ELI register lists SI as "under development").

The data comes from the backend at `https://pisrs.si/api` (from `/assets/config.json`). The front end **guards it with a proof-of-work challenge** (`GET /api/a` returns a hex problem; the client brute-forces a nonce, then calls `GET /api/a/{solution}` before the data calls). That is a deliberate anti-bot gate. Community prior art scraped the endpoints behind it: `Ansvar-Systems/slovenian-law-mcp` used `/api/rezultat/zbirka/id/{ZAKO…}` → `besedilo.npbVerzije[]`, then `/api/rezultat/neuradno-precisceno-besedilo/{npbId}/details`. That repo was **archived in July 2026**. We do not solve or bypass the challenge. Its presence is PISRS saying "no scripted access here", and the archive-first design avoids this kind of fragile scraping anyway.

### B. **PISRS NPB files** ✔ the fetch source

```
https://pisrs.si/api/datoteke/integracije/{fileId}
```

Keyless and **not behind the proof-of-work**. These are the "download" links of each NPB, and search engines index them. Each NPB is published in two adjacent file ids, one per format:

| fileId | `Content-Disposition` | Type |
|---|---|---|
| 358727637 | `filename=ZAKO4697_NPB36.html` | `text/html; charset=UTF-8`, 388 KB |
| 358727643 | `filename=ZAKO4697_NPB36.pdf` | `application/pdf`, 106 pages |

**Use the HTML.** It is generated, clean semantic markup (one `<div class="mainText">`), built for parsing:

| CSS class | Meaning | Maps to |
|---|---|---|
| `center bold uppercase naslov` | act title (`ZAKON o dohodnini (ZDoh-2)`) | `InstrumentIR.title['sl']` |
| `center bold npb` | `(neuradno prečiščeno besedilo št. 36)` | version number |
| `navezava-npb` | `Datum začetka uporabe: 05.03.2026` at the top; per-article `Opomba: …` application notes further down | version start; unit metadata |
| `center uppercase poglavje` / `oddelek` / `center pododdelek` | chapter / section / subsection (`I. SPLOŠNE DOLOČBE`) | path breadcrumbs |
| `center bold clen` | article heading `122. člen`, `113.a člen` | one `legal_unit` (path `c122`, `c113_a`) |
| `zamik textJustify odstavek` | paragraph `(1) …` | text |
| `… stevilcna_tocka`, `alinea_*`, `crkovna_tocka_*` | points / indents | text |
| `tabela` | tables (art. 122 schedule) | text, keep the table |
| `clenNovele` | **amending acts' own transitional and final articles**, appended after the main text | separate units (`novela/<act>/cN`), not articles of the act |
| `gray textJustify opozorilo` | "unofficial text, no liability" disclaimer | metadata |

The opening block lists every act consolidated into this NPB with its gazette reference (`Zakon o … – ZDoh-2E (Uradni list RS, št. 10…)`). That is the amendment trail and goes into `metadata`. Verified on ZDoh-2 NPB36: **176 articles**, application date **05.03.2026**, last listed amendment ZINR (UL RS 40/25). Art. 113.a (the 7 % reduction for new residents) carries `se uporablja za davčna leta, ki se začnejo od vključno 1. januarja 2025`, which matches CR §2024–2025.

**Point-in-time.** One NPB = one dated consolidation. A recent file prints its start date (`Datum začetka uporabe`) and no end date; an older file prints neither (§3). With dates from the file alone this is the FR LEGI shape, not the LT closed-range shape: emit `valid_to=None` and let the loader's `_chain_versions` close each predecessor. With dates from the index, emit the closed range as given. Use the *application* date (`začetek uporabe`), not entry into force (`veljavnost`). Slovenian law distinguishes the two, and EUROMOD cares about application.

**As-published acts are files too.** A never-amended act is served the same way under version `NPB0`: the 2026 PIT pravilnik is `PRAV15981_NPB0.pdf` (file `419843757`). So the yearly regulations (§1, channel 2) do not need Uradni list.

**Take the HTML, never the PDF, for anything with a table.** Plain text extraction of the pravilnik's PDF detaches the amounts from their labels (the allowance table reads «invalidu s 100 % telesno okvaro 20.196,38 / zavezancu po dopolnjenem 70. letu eura / … 1.665,58»: three labels, amounts shifted by a line). A verbatim quote would still "match" such text while pairing the wrong amount with the wrong allowance. The adapter must refuse a PDF file, or parse it by layout.

**What B lacks: resolve.** File ids are opaque, and nothing public maps `ZAKO4697` + a date to `358727637`. Enumerating ids is out of the question.

### C. PISRS sitemap ✔ discovery, not resolve

`robots.txt` allows everything but `/iskanje` and points to `https://pisrs.si/sitemap.xml`, a sitemap index **regenerated daily** (`lastmod` = today) over:

- `api/sitemap/sitemap_pregledPredpisa_id{1..5}.xml`: one URL per act (`pregledPredpisa?id=ZAKO4697`);
- `api/sitemap/sitemap_pregledNpb{1..4}.xml`: NPB pages, keyed by the pair (act, amending act that produced the NPB): `pregledNpb?idPredpisa=ZAKO123&idPredpisaChng=ZAKO838`. 34 507 URLs in total.

**It is not complete.** ZDoh-2 has 36 NPBs, but the sitemap lists only two of them (`idPredpisaChng=ZAKO6388` and `ZAKO7487`). It carries no file ids and no dates either. Use it to discover act ids (`pregledPredpisa_id*`) and to find a hint of an NPB page. Do not use it for resolve or as a staleness detector.

### D. **API-PISRS, the public developer API** ✔ resolve and fetch, once a token is issued

*Found on 2026-11-27, after the first version of this analysis had concluded that no public API existed. It is a separate app that the main site does not link from its code.*

- Portal and instructions: `https://pisrs.si/swagger` («PISRS API za razvijalce»).
- API description (OpenAPI): `https://pisrs.si/swagger/PisrsAPI.json`.
- Backend: `https://pisrs.si/extapi`, every query with an `X-API-Key` header.
- Data «se osvežujejo enkrat dnevno (praviloma do 7. ure zjutraj)»: refreshed once a day.

**Access is self-service and open to anyone.** «Za dovoljenje za dostop do zbirk in preizkus API lahko zaprosi vsaka oseba.» The request is `POST /api-access/request-access` (form fields `organizacija` and `email`, both required; no key needed for this call). The PISRS administrator approves it, and the token arrives by e-mail. On the portal: section «Pridobivanje pravic za dostop do API-ja» → *Try it out* → *Execute*.

The calls that matter (27 in all; the rest are other collections, municipal acts and code lists):

| Call | Returns | Use |
|---|---|---|
| `GET /predpis/register-predpisov` | acts in force. Filters: `mopedID` (the `ZAKO…` id), `sop`, `eva`, `epa`, `vrstaAkta`, date ranges; `page`, `pageSize` ≤ 1000 | act metadata: `naziv`, `kratica`, `citat`, `sop`, `mopedId`, `datumZacetkaUporabe`, `datumKoncaUporabe`, `datumZacetkaVeljavnosti`, `datumPrenehanjaVeljavnosti` |
| same record, relation lists | `posegiVPredpis` (acts amending it), `podrejeniPredpisi` (subordinate acts), `podlaga` (legal basis), `vplivaNaPredpise` | **finds the yearly pravilniki** as subordinate acts of ZDoh-2, and the amendment chain |
| `GET /predpis/register-predpisov/seznam` | every act: title + MOPED id | the alias table |
| `GET /npb?sop=2006-01-5013` | the NPBs of an act: `id`, `naziv`, `datumDokumenta`, `stevilkaDokumenta` | **resolve**: the version list |
| `GET /besedilo/{idZbirkaElement}` | `text/html`. An act id returns the as-published text; an NPB id returns that consolidation | **fetch** |
| `GET /predpis/neveljavni-predpisi` | acts no longer in force | last year's pravilnik once it has lapsed |

⚠️ Not called yet (no token). To confirm with one:
- **The NPB record has no application date.** It carries a document date and a document number such as `2022-01-0769-2006-01-5013-npb30`, which embeds the SOP of the amending act that produced it. The start of application then comes from the text itself (recent NPBs print it) or from the amending act's register record.
- Whether `/besedilo` returns the same class-tagged HTML as the B files.
- Rate limits and terms, which the portal does not state.

**A second, internal API is not for us.** `https://pisrs.si/api/v3/api-docs` describes `predpis-ext` and `comment-ext` calls, also behind an `X-API-Key`. They serve government systems (MOPED, the drafting system; replies to public comments) and are not what the portal's token is for.

### E. Uradni list RS (uradni-list.si) — as-published texts and the yearly pravilniki

The official gazette, free since 1991, with stable URLs keyed by SOP number: `https://www.uradni-list.si/glasilo-uradni-list-rs/vsebina/2024-01-3439/<slug>` (PDFs under `/files/RS_-YYYY-NNN-…PDF`). Under the 2025 *Zakon o objavljanju v Uradnem listu* (**ZOUL**, UL RS 2025-01-2953) the gazette is published electronically through PISRS. Relevance:

- The **annual pravilniki and adjustment notices** (channel 2) are single-version acts. Their as-published text *is* the text in force for that year, so they need no consolidation. Either Uradni list or B can serve them (a pravilnik also gets a PISRS card).
- The as-published amending acts, if a parameter ever needs the amending text itself.

⚠️ **Not readable from this dev box.** uradni-list.si answers with a certificate for `*.uradni-list.si` issued by a **Fortinet appliance's built-in CA** (`CN=FG200FT922950218`), which no trust store accepts. The EC root CAs are installed here, so this is not the EC proxy's usual re-signing. Whose appliance it is (a gateway on our network path, or Uradni list's own firewall answering in place of the site) is not established. Nothing was read past the invalid certificate, so the page structure is unprobed. Re-test from the worker's deployment network before relying on this source.

### F. Other sources — documentation and cross-checks only

- **OPSI** (`podatki.gov.si`, CKAN): searched for `pisrs`, `predpisi`, `uradni list`, `zakonodaja`, `register predpisov`. **No legislation dataset.** Slovenia, unlike LT, does not publish its register as open data.
- **Ansvar-Systems/slovenian-law-mcp** (archived 2026-07): its `scripts/ingest-pis.ts` documents the internal endpoints and the `npbVerzije` shape. It took only the *latest* NPB, so it had no point-in-time history. Its `sources.yml` records the licence basis: statutory texts are not protected by copyright (ZASP art. 9(1)(2)); unofficial *translations* are.
- **Commercial consolidations**: racunovodstvo.net (has a per-act change timeline, *časovnica*), tax-fin-lex.si, IUS-INFO. Useful to cross-check a value; never a source.
- **FURS** (fu.gov.si, *Letna odmera dohodnine*): the tax administration's published scale per year. A cross-check for the canary.
- **English**: PISRS has a "zakonodaja v angleščini" page (unofficial translations of major acts, not kept current). Display convenience only; MT-EN stays the retrieval path.

## 3. Recommended design

**Fetch (available today, no token): B, the NPB HTML files.** Store the response verbatim in `fetch_snapshots`. Parse one `legal_unit` per `clen`, one `legal_unit_versions` row per (article × NPB) with `validity [datumZacetkaUporabe, ∞)`, `unit_texts` `lang='sl'`. Each article's `Opomba` note goes into unit metadata, *and* stays in the text so the extract check can quote it. The `clenNovele` transitional articles become their own units. `national_id` = zunanji ID (`ZAKO4697`), citation `ZDoh-2 122. člen`. The canonical citation URL is `https://pisrs.si/pregledPredpisa?id=ZAKO4697`; also record the SOP/ELI and the file id. Trust class: **evidence**. The NPB is "unofficial" by name, but it is the government's own consolidation, in the same position as FR LEGI consolidations; the disclaimer goes into metadata.

**Resolve and fetch (target): D, API-PISRS.** Request the token on the portal (§2 D). Resolve = `/npb?sop=…` for the version list, plus the register record of each amending act for its application date. Fetch = `/besedilo/{id}`. The B files stay as a cross-check and as the fallback.

**Resolve (until the token arrives, or if it is refused):**
1. An alias table, citation → zunanji ID (`ZDoh-2` → `ZAKO4697`), like LT's `KNOWN_ACTS`.
2. A **curated manifest** of NPB file ids per act for the EUROMOD window (NPB number, file id, application start and end dates), seeded by hand from the PISRS page in a browser. Every file names its act and NPB number, and the adapter refuses a mismatch. **The dates must be in the manifest**: not every file prints one. ZDoh-2 NPB36 does (`Datum začetka uporabe: 05.03.2026`); ZDoh-2 NPB2, ZPIZ-2 NPB2 and PRAV3562 NPB43 carry the NPB number only. The PISRS page shows both dates per version («Datum začetka uporabe: 01.07.2021 Datum prenehanja uporabe: 31.03.2023» for ZSDP-1 NPB6, seen in a search snippet), so superseded versions arrive as closed ranges.

   **Attempt of 2026-11-27 to build this index by machine: no usable result.**
   - The web app's data call (`/api/rezultat/zbirka/id/ZAKO4697`) was not made. It sits behind the proof-of-work check (§2 A).
   - Search engines gave the act ids above but only seven file ids. Two of them are useful: ZDoh-2 NPB36 and the 2026 pravilnik. The rest are old versions as PDF (ZDoh-2 NPB2, ZPIZ-2 NPB2, ZUJF NPB10, `ZAKO1431` NPB27, `PRAV3562` NPB43).
   - Searching for a file by its own title (`"ZAKO4697 NPB35"`) returns nothing, so a version cannot be targeted.
   - Gazette publications have a by-number address on PISRS (`/api/uradni-list/objava/u20261508.pdf`, from a search result). The same shape for 2024 (`u20243439.pdf`) answers HTTP 500, so it does not reach back to the years we need.
3. **Staleness is the weak point.** The sitemap (C) is incomplete, so nothing public says when a new NPB appears. The canaries below have to catch a stale manifest: a new yearly pravilnik missing from the corpus, or an NPB older than a known amendment. API-PISRS (D) removes the problem: its NPB list is refreshed daily.
4. For the scout: `pisrs.si/api/datoteke/integracije/\d+` URLs appear in search results (ZDoh-2 NPB36 and the 2026 pravilnik were both found that way), so `id_pattern` can harvest them. The file names itself (`Content-Disposition: ZAKO4697_NPB36.html`, then NPB number and date in the body), so an id nobody curated still files under the right act and version. Search engines return the PDF as often as the HTML; the adapter refuses the PDF (§2 B).
5. **Alert for new versions.** PISRS lets a signed-in user subscribe to an act and to gazette notifications by e-mail (seen in the app's code: `subscribe`, `list-subscriptions`, `obvescanje-ul`; not tried). One analyst subscribed to the anchor acts gets told when the manifest needs a new line.

**Annual pravilniki and adjustment notices.** Ingest each year's act as its own one-version instrument (the LT *nutarimai* question, answered the same way). Retrieval for a PIT parameter in system year Y must find the pravilnik *za leto Y*. Without it, the pipeline will "confirm" art. 122's base 8 500 € against EUROMOD's 9 210,26 €.

**Freshness canaries.**
- 2025: pravilnik za leto 2025 (SOP 2024-01-3439), first bracket 9 210,26 €, general allowance 5 260 €.
- 2026: pravilnik za leto 2026 (PISRS `PRAV15981`, file `419843757` = `PRAV15981_NPB0.pdf`; «Ta pravilnik začne veljati 1. januarja 2026»), general allowance **5 551,93 €**, first dependent child 2 995,83 €. Read from the PISRS file.
- ZDoh-2: latest NPB ≥ NPB36 / 05.03.2026.
- ZDOsk-1: LTC contribution in force from 1 July 2025.

**Anchor acts.** Ids confirmed on 2026-11-27 from PISRS page titles in search results (ZDoh-2 also from its file). The "latest NPB" column is what search snippets showed and is **not verified**:

| Act | Zunanji ID | Latest NPB seen | Covers |
|---|---|---|---|
| Zakon o dohodnini (**ZDoh-2**) | `ZAKO4697` | 36, from 05.03.2026 (verified in the file) | PIT rates, allowances |
| Zakon o prispevkih za socialno varnost (**ZPSV**) | `ZAKO984` | 14 | social contribution rates |
| Zakon o pokojninskem in invalidskem zavarovanju (**ZPIZ-2**) | `ZAKO6280` | 26 or later | pensions |
| Zakon o zdravstvenem varstvu in zdravstvenem zavarovanju (**ZZVZZ**) | `ZAKO213` | ? | health insurance, the compulsory health contribution |
| Zakon o dolgotrajni oskrbi (**ZDOsk-1**) | `ZAKO8819` | 2 | long-term care contribution |
| Zakon o starševskem varstvu in družinskih prejemkih (**ZSDP-1**) | `ZAKO6688` | 9, from 01.06.2026 | parental and family benefits |
| Zakon o socialno varstvenih prejemkih (**ZSVarPre**) | `ZAKO5609` | 12 | financial social assistance, income support |
| Zakon o uveljavljanju pravic iz javnih sredstev (**ZUPJS**) | `ZAKO4780` | 24, from 01.06.2026 | means-test rules, child benefit, scholarships |
| Zakon o urejanju trga dela (**ZUTD**) | `ZAKO5840` | 18 | unemployment benefit |
| Zakon za uravnoteženje javnih financ (**ZUJF**) | `ZAKO6388` | ? | austerity overrides of many amounts |
| Pravilnik … lestvice za odmero dohodnine za leto 2026 | `PRAV15981` | 0 (as published) | PIT amounts 2026 |

Still to find: the yearly PIT pravilniki for 2022–2025, the minimum-wage act and its yearly amount, the March adjustment notices. Check the list against the CR's policy chapters once the SI parameter export exists.

**ZDoh-2 art. 2 sets the temporal rule itself:** «Dohodnina se ugotavlja po določbah zakona, ki velja na dan 1. januarja leta, za katero se dohodnina odmerja» (income tax is assessed under the law in force on 1 January of the year it is assessed for). SI PIT parameters are therefore candidates for `temporal_basis: start_of_year`. Decide in curation, on EUROMOD's own history, as for FR.

## 4. What transposes from FR/LT

- **Same triangle, and the official API corner wins, as for LT.** The official portal is human-only (PoW-gated SPA). The official API (API-PISRS, §2 D) serves both resolve and fetch, behind a token anyone can request. It is not on the national open-data portal (OPSI is empty), which is why the first pass missed it. The community mirror is archived and relied on the gated web-app API. The per-version **files** (B) are a keyless second official surface.
- **Open-ended versions like FR**, not closed ranges like LT. The loader's chaining handles it.
- **The FR staleness trap applies only to the fallback.** A hand-kept manifest goes stale the day a new NPB appears, with no complete public listing to detect it. API-PISRS lists the NPBs and is refreshed daily; the canaries stay mandatory either way.
- **Language.** Slovenian has no PostgreSQL stemmer. Seed `lang_fts_config` with `simple` + unaccent, as for LT. BGE-M3 covers Slovenian.

## 5. Open points

1. **Token for API-PISRS: requested on 2026-11-27, pending approval.** Sent through `POST /api-access/request-access` as «European Commission - JRC»; the server answered HTTP 200 with an empty body, which is what the API description declares for this call. The token comes by e-mail once the PISRS administrator approves. Then run the three checks listed in §2 D. `pisrs.svz@gov.si` is the contact if no answer comes.
2. **Terms of use.** `pisrs.si/aktualno/pogoji-uporabe` is an SPA page; read it in a browser. ZASP art. 9 puts statutory texts outside copyright, but the portal's terms still govern automated access.
3. **NPB history depth.** Confirm that PISRS keeps the *older* NPB files (e.g. the NPB in force in 2022–2024) downloadable, not only the latest. Check in a browser on ZAKO4697's NPB list.
4. **Uradni list** page/PDF structure, probed once the EC CA is trusted.
5. **Seed rows**: `jurisdictions` SI, `sources` `SI-PISRS` (+ `SI-UL` if Uradni list is used), `lang_fts_config` `sl`. None of these rows exists in `db/seed.sql` yet.
6. **No SI EUROMOD export** in `extracted_parameters/enriched/`. Parameter routing (`national_team` values, `temporal_basis`) waits for it.

## 6. Network notes for probing from the Commission network (27 Nov 2026)

The EC proxy answers **407 to non-browser User-Agents** on some hosts, pisrs.si included; send a browser UA when probing from the EC network. That is a property of our network, not of PISRS. uradni-list.si presents a Fortinet-issued certificate here (§2 E), cause unknown. Re-check both from the worker's own network before writing the fetcher's politeness and retry rules.
