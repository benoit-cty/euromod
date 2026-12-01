"""Parser, resolver and adapter tests for Italy's Normattiva payloads (inline fixtures).

Fixtures are trimmed excerpts of real payloads fetched on 2026-11-27: the act
pages of normattiva.it (D.P.R. 917/1986, L. 207/2024) and the open-data API's
answers to ``POST /atto/dettaglio-atto-urn``. Trimmed means commi and tree
entries were removed; what is left is the source's own markup.
"""

import json
from datetime import date
from uuid import uuid4

import pytest
from nomotheca_ingest.core.ir import CitationRef, Snapshot, SourceRef, VersionStatus
from nomotheca_ingest.core.routing import route_url
from nomotheca_ingest.countries.it.adapter import IT_URL_SOURCE, ItAdapter
from nomotheca_ingest.countries.it.parser import (
    canonical_urn,
    normalise_id,
    parse_normattiva,
    read_act_page,
    select_document,
    split_urn,
)
from nomotheca_ingest.countries.it.render import render_article, unmark
from nomotheca_ingest.countries.it.resolver import ItResolver

TUIR = "urn:nir:stato:decreto.del.presidente.della.repubblica:1986-12-22;917"
BUDGET_2025 = "urn:nir:stato:legge:2024-12-30;207"
ISEE = "urn:nir:stato:decreto.del.presidente.del.consiglio.dei.ministri:2013-12-05;159"


def _link(label: str, **query: object) -> str:
    """One tree link, in the portal's own markup."""
    fields = {
        "versione": 1,
        "idGruppo": 1,
        "flagTipoArticolo": 0,
        "codiceRedazionale": "086U0917",
        "idArticolo": 1,
        "idSottoArticolo": 1,
        "idSottoArticolo1": 10,
        "dataPubblicazioneGazzetta": "1986-12-31",
        "progressivo": 0,
        **query,
    }
    href = "/atto/caricaArticolo?" + "".join(f"art.{key}={value}&" for key, value in fields.items())
    return f"""<a href="" onclick="return showArticle('{href}', this);" class="numero_articolo">{label}</a>"""


# The income tax code's page: the approving decree's own «1» (flagTipoArticolo
# -1) before the code's article 1, a heading that opens a title and its first
# chapter at once, a «bis» article, and the hidden list of an article's older
# versions (class agg-…), which is not a list of articles.
TUIR_PAGE = f"""<!DOCTYPE html><html lang="it"><head>
<title>DECRETO DEL PRESIDENTE DELLA REPUBBLICA 22 dicembre 1986, n. 917 - Normattiva</title></head><body>
<a href="/atto/caricaDettaglioAtto?atto.dataPubblicazioneGazzetta=1986-12-31&atto.codiceRedazionale=086U0917&tipoDettaglio=multivigenza&qId=">multivigente</a>
<div id="titoloAtto" class="data_info text-center my-1"> <h2 style="font-size: 20px;font-weight: 300;" >
		DECRETO DEL PRESIDENTE DELLA REPUBBLICA
			22
			dicembre
			1986, n. 917
		</h2 >
	</div>
    <h3 style="font-size: 18px;font-weight: 300; margin-bottom: 15px;">Approvazione del testo unico delle imposte sui redditi.
</h3>
<div id="albero">
<!-- AGGIUNGERE TIPO RICERCA	 -->
<ul><li class="box_articoli"><span>Articoli</span></li><li><img src="/images/albero_atto/link_v2.png" title="elemento grafico"/>{
    _link("1", idGruppo=0, flagTipoArticolo=-1)
}</li><li class="condiv singolo_risultato_collapse"><div class="collapse-div text-center"><div class="collapse-header"><a class="" data-toggle="collapse" data-target="#coll_1" aria-expanded="true" aria-controls="coll_1">TITOLO I</a></div><span class="snippets"><div id="coll_1" class="collapse show">IMPOSTA SUL REDDITO DELLE PERSONE<br/>FISICHE<br/><br/>Capo<br/>I<br/>DISPOSIZIONI GENERALI</div></span></div></li><li><img src="/images/albero_atto/link_v2.png" title="elemento grafico"/>{
    _link("1", versione=2)
}</li><li><img src="/images/albero_atto/link_v2.png" title="elemento grafico"/>{
    _link("10", versione=33, idArticolo=10)
}</li><li><img src="/images/albero_atto/link_v2.png" title="elemento grafico"/>{
    _link("10 bis", versione=2, idArticolo=10, idSottoArticolo=2)
}</li><li><a href="javascript:;" onclick="showUpdatesArticle(this.id)" id="a11-1-0" target="_self"><img src="/images/albero_atto/link_v2_aggiornamenti.png" title=""/></a>{
    _link("11", versione=26, idArticolo=11)
}<li class="agg-a11-1-0 d-none"><a target="mainFrame"><img src="/images/albero_atto/link_v2_lista_aggiornamenti.png" title=""/></a>{
    _link("agg.24", versione=25, idArticolo=11, imUpdate="true")
}</li><li class="agg-a11-1-0 d-none"><a target="mainFrame"><img src="/images/albero_atto/link_v2_lista_aggiornamenti.png" title=""/></a>{
    _link("orig.", versione=1, idArticolo=11, imUpdate="true")
}</li></li><li class="condiv singolo_risultato_collapse"><div class="collapse-div text-center"><div class="collapse-header"><a class="" data-toggle="collapse" data-target="#coll_2" aria-expanded="true" aria-controls="coll_2">Capo II</a></div><span class="snippets"><div id="coll_2" class="collapse show">REDDITI FONDIARI</div></span></div></li><li><img src="/images/albero_atto/link_v2.png" title="elemento grafico"/>{
    _link("25", versione=4, idArticolo=25)
}</li><li class="condiv singolo_risultato_collapse"><div class="collapse-div text-center"><div class="collapse-header"><a class="" data-toggle="collapse" data-target="#coll_3" aria-expanded="true" aria-controls="coll_3">TITOLO IV</a></div><span class="snippets"><div id="coll_3" class="collapse show">((DISPOSIZIONI VARIE, TRANSITORIE E FINALI))</div></span></div></li><li><img src="/images/albero_atto/link_v2.png" title="elemento grafico"/>{
    _link("188 bis", versione=5, idGruppo=21, idArticolo=188, idSottoArticolo=2)
}</li></ul>
</div>
</div>
<!-- Modal -->
<div class="modal fade" tabindex="-1" role="dialog" id="modalSearchedWords"><ul><li>not the tree</li></ul></div>
</body></html>
""".encode()

# A budget law's page: article 1 in pages of 100 commi, then the annexes, two
# of which are accounts (not fetched).
_B = {"codiceRedazionale": "24G00229", "dataPubblicazioneGazzetta": "2024-12-31"}
BUDGET_PAGE = f"""<html><head><title>LEGGE 30 dicembre 2024, n. 207 - Normattiva</title></head><body>
<a href="/atto/caricaDettaglioAtto?atto.dataPubblicazioneGazzetta=2024-12-31&amp;atto.codiceRedazionale=24G00229&amp;tipoDettaglio=originario">originario</a>
<div id="titoloAtto" class="data_info text-center my-1"> <h2>LEGGE 30 dicembre 2024, n. 207</h2></div>
<h3 style="font-size: 18px;">Bilancio di previsione dello Stato per l'anno finanziario 2025 e bilancio pluriennale per il triennio 2025-2027. (24G00229)
</h3>
<div id="albero">
<ul><li class="box_articoli"><span>Articoli</span></li><li class="condiv singolo_risultato_collapse"><div class="collapse-div text-center"><div class="collapse-header"><a class="" data-toggle="collapse" data-target="#coll_1" aria-expanded="true" aria-controls="coll_1">PARTE I</a></div><span class="snippets"><div id="coll_1" class="collapse show">SEZIONE I: MISURE QUANTITATIVE PER LA REALIZZAZIONE DEGLI OBIETTIVI PROGRAMMATICI</div></span></div></li><li><a href="javascript:;" onclick="showUpdatesArticle(this.id)" id="a1-1-0" target="_self"><img src="/images/albero_atto/link_v2_aggiornamenti.png" title=""/></a>{
    _link("1 (commi 1-100)", versione=33, progressivo=1, **_B)
}</li><li><img src="/images/albero_atto/link_piatto.gif" title=""/>{
    _link("1 (commi 101-200)", versione=33, progressivo=2, **_B)
}</li><li><img src="/images/albero_atto/link_piatto.gif" title=""/>{
    _link("1 (commi 901-908)", versione=33, progressivo=10, **_B)
}<li class="agg-a1-1-0 d-none"><a target="mainFrame"><img src="/images/albero_atto/link_v2_lista_aggiornamenti.png" title=""/></a>{
    _link("agg.31 (commi 1-100)", versione=32, progressivo=1, imUpdate="true", **_B)
}</li></li><li class="condiv singolo_risultato_collapse"><div class="collapse-div text-center"><div class="collapse-header"><a class="" data-toggle="collapse" data-target="#coll_2" aria-expanded="true" aria-controls="coll_2">PARTE II</a></div><span class="snippets"><div id="coll_2" class="collapse show">SEZIONE II: APPROVAZIONE DEGLI STATI DI PREVISIONE</div></span></div></li><li><img src="/images/albero_atto/link_v2.png" title="elemento grafico"/>{
    _link("2", idGruppo=2, idArticolo=2, **_B)
}</li></ul>
<div class="allegati_lista">
<ul>
<li class="box_articoli">
<span>Allegati</span>
</li>
</ul>
<ul><li class="box_allegati_small"><span>Allegato I</span></li><li><img src="/images/albero_atto/link_v2.png" title="elemento grafico"/>{
    _link("Allegato I", idGruppo=3, flagTipoArticolo=1, **_B)
}</li><li class="chiusura"><img src="/images/albero_atto/chiusura.jpg" title="Elemento grafico"/></li><li class="box_allegati_small"><span>Tabelle A e B</span></li><li><img src="/images/albero_atto/link_v2.png" title="elemento grafico"/>{
    _link("Tabelle A e B", idGruppo=3, flagTipoArticolo=7, **_B)
}</li><li class="chiusura"><img src="/images/albero_atto/chiusura.jpg" title="Elemento grafico"/></li><li class="box_allegati"><span>Quadri generali riassuntivi</span></li><li><img src="/images/albero_atto/link_v2.png" title="elemento grafico"/>{
    _link("Quadri generali riassuntivi", idGruppo=3, flagTipoArticolo=8, **_B)
}</li><li class="chiusura"><img src="/images/albero_atto/chiusura.jpg" title="Elemento grafico"/></li><li class="box_allegati_small"><span>Stati di previsione</span></li><li>{
    _link("Stati di previsione", versione=2, idGruppo=3, flagTipoArticolo=9, **_B)
}</li><li class="chiusura"><img src="/images/albero_atto/chiusura.jpg" title="Elemento grafico"/></li></ul></div>
</div>
</body></html>
""".encode()

# What the portal answers, with status 200, to an act it does not know.
ERROR_PAGE = b"<html><head><title>Normattiva - Errore</title></head><body>Errore nel caricamento delle informazioni</body></html>"

_HEAD = """<div class="bodyTesto">
        <h2 class="preamble-title-akn"></h2>
        <h2 class="preamble-end-akn"></h2>
        <h2 class="article-num-akn" id="art_11">Art. 11</h2>
        <div class="article-heading-akn">(Determinazione dell'imposta)</div>"""

_COMMA_2BIS = """
            <div class="art-comma-div-akn">
                <span class="comma-num-akn">2-bis. </span><span class="art_text_in_comma">Se alla formazione del reddito complessivo concorrono soltanto redditi fondiari di cui all'articolo 25 di importo complessivo non superiore a 500 euro, l'imposta non &egrave; dovuta. (133) </span>
            </div>
            <div class="art-comma-div-akn">
                <span class="comma-num-akn">3. </span><span class="art_text_in_comma">L'imposta netta &egrave; determinata operando sull'imposta lorda, fino alla concorrenza del suo ammontare, le detrazioni previste negli articoli 12, 13,
                    <div class="ins-akn" eId="ins_1">((15, 16 e 16-bis))</div>
                     nonch&egrave; in altre disposizioni di legge.
                    <br>

                </span>
            </div>
        </div>"""

_NOTE_133 = """
        <div class="art_aggiornamento-akn">
            <div class="art_aggiornamento_separator-akn">-------------</div>
            <div class="art_aggiornamento_title-akn">AGGIORNAMENTO (133)</div>
            <div class="art_aggiornamento_testo-akn">
                <br>
                 La <a href="http://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:legge:2007-12-24;244" target="_blank">L. 24 dicembre 2007, n. 244</a> ha disposto (con l'art. 1, comma 14) che "La disposizione di cui al comma 13 si applica a decorrere dal periodo d'imposta in corso al 31 dicembre 2007".
            </div>
        </div>"""

# TUIR art. 11 as in force from 1 January 2022: the whole of comma 1 is an
# insertion, printed between double parentheses outside any numbered comma.
ART_11_2022 = (
    _HEAD
    + """
        <div class="article-pre-comma-text-akn">
            <div class="ins-akn" eId="ins_1">
                ((1. L'imposta lorda &egrave; determinata applicando al reddito complessivo, al netto degli oneri deducibili indicati nell'articolo 10, le seguenti aliquote per scaglioni di reddito:
                <br>
                 a) fino a 15.000 euro, 23 per cento;
                <br>
                b) oltre 15.000 euro e fino a 28.000 euro, 25 per cento;
                <br>
                c) oltre 28.000 euro e fino a 50.000 euro, 35 per cento;
                <br>
                 d) oltre 50.000 euro, 43 per cento))
            </div>
        </div>
        <div class="art-commi-div-akn">"""
    + _COMMA_2BIS
    + _NOTE_133
    + "\n    </div>"
)

# From 1 January 2025: every piece of comma 1 is marked on its own, and the
# closing full stop sits outside the marker.
ART_11_2025 = (
    _HEAD
    + """
        <div class="art-commi-div-akn">
            <div class="art-comma-div-akn">
                <div>
                    <div class="pointedList-first-akn">
                        <span class="comma-num-akn">1. </span>
                        <div class="ins-akn" eId="ins_1">((L'imposta lorda &egrave; determinata applicando al reddito complessivo, al netto degli oneri deducibili indicati nell'articolo 10, le seguenti aliquote per scaglioni di reddito:))</div>
                    </div>
                    <div class="pointedList-rest-akn">
                        a)
                        <div class="ins-akn" eId="ins_2">((fino a 28.000 euro, 23 per cento;))</div>
                    </div>
                    <div class="pointedList-rest-akn">
                        b)
                        <div class="ins-akn" eId="ins_3">((oltre 28.000 euro e fino a 50.000 euro, 35 per cento;))</div>
                    </div>
                    <div class="pointedList-rest-akn">
                        c)
                        <div class="ins-akn" eId="ins_4">((oltre 50.000 euro, 43 per cento))</div>
                        .
                        <br>

                    </div>
                </div>
            </div>"""
    + _COMMA_2BIS
    + _NOTE_133
    + "\n    </div>"
)

# From 1 January 2026: one rate changed, in mid-sentence.
ART_11_2026 = (
    _HEAD
    + """
        <div class="art-commi-div-akn">
            <div class="art-comma-div-akn">
                <div>
                    <div class="pointedList-first-akn">
                        <span class="comma-num-akn">1. </span>L'imposta lorda &egrave; determinata applicando al reddito complessivo, al netto degli oneri deducibili indicati nell'articolo 10, le seguenti aliquote per scaglioni di reddito:
                        <br>

                    </div>
                    <div class="pointedList-rest-akn">
                        a) fino a 28.000 euro, 23 per cento;
                        <br>

                    </div>
                    <div class="pointedList-rest-akn">
                        b) oltre 28.000 euro e fino a 50.000 euro,
                        <div class="ins-akn" eId="ins_1">((33 per cento))</div>
                        ;
                        <br>

                    </div>
                    <div class="pointedList-rest-akn">
                        c) oltre 50.000 euro, 43 per cento.
                        <br>

                    </div>
                </div>
            </div>"""
    + _COMMA_2BIS
    + _NOTE_133
    + "\n    </div>"
)

# From 1 January 2027 the whole code is repealed; every article reads this.
ART_11_2027 = """<div class="bodyTesto">
        <h2 class="preamble-title-akn"></h2>
        <h2 class="preamble-end-akn"></h2>
        <h2 class="article-num-akn" id="art_11">Art. 11</h2>
        <span class="art-just-text-akn">
            <div class="ins-akn" eId="ins_1">((PROVVEDIMENTO ABROGATO DAL <a href="http://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:decreto.legislativo:2026-06-19;117" target="_blank">D.LGS. 19 GIUGNO 2026, N. 117</a>))</div>
        </span>
    </div>"""

NOT_YET = """<div class="bodyTesto">
        <h2 class="preamble-title-akn"></h2>
        <h2 class="preamble-end-akn"></h2>
        <h2 class="article-num-akn" id="art_16-ter">Art. 16-ter</h2>
        <span class="art-just-text-akn">Art. 16 ter NON ANCORA ESISTENTE O VIGENTE</span>
    </div>"""


def _atto(html: str, start: str, end: str, **fields: object) -> dict:
    """One API answer's ``atto``, with the income tax code's identity unless overridden."""
    return {
        "titolo": "DECRETO DEL PRESIDENTE DELLA REPUBBLICA 22 dicembre 1986, n. 917",
        "sottoTitolo": "Approvazione del testo unico delle imposte sui redditi.\n",
        "articoloHtml": html,
        "tipoProvvedimentoDescrizione": "DECRETO DEL PRESIDENTE DELLA REPUBBLICA",
        "tipoProvvedimentoCodice": "PPR",
        "annoProvvedimento": 1986,
        "meseProvvedimento": 12,
        "giornoProvvedimento": 22,
        "numeroProvvedimento": 917,
        "tipoSupplementoCode": "SO",
        "numeroSupplemento": 126,
        "annoGU": 1986,
        "meseGU": 12,
        "giornoGU": 31,
        "numeroGU": 302,
        "dataPubblicazioneInGazzetta": None,
        "articoloDataInizioVigenza": start,
        "articoloDataFineVigenza": end,
        "testoInVigore": None,
        **fields,
    }


def _answer(atto: dict | None = None, lista: list[dict] | None = None) -> dict:
    return {
        "code": None,
        "message": None,
        "data": {"atto": atto, "lista": lista, "message": "ricerca effettuata con successo"},
        "success": True,
    }


def _bundle(urn: str, answers: list[tuple[str, dict]]) -> bytes:
    """An article bundle as ``fetcher.fetch_article`` archives it."""
    return json.dumps(
        {
            "urn": urn,
            "window_start": "2022-01-01",
            "responses": [{"urn": f"{urn}!vig={day}", "status": 200, "body": body} for day, body in answers],
        },
        ensure_ascii=False,
    ).encode("utf-8")


# The article's real chain from 2022 on (the 2024 states, which differ by an
# update note only, are left out): 4 brackets, 3 brackets, 33 per cento, repealed.
ART_11_BUNDLE = _bundle(
    f"{TUIR}~art11",
    [
        ("2022-01-01", _answer(_atto(ART_11_2022, "20220101", "20241231"))),
        ("2025-01-01", _answer(_atto(ART_11_2025, "20250101", "20251231"))),
        ("2026-01-01", _answer(_atto(ART_11_2026, "20260101", "20261231"))),
        ("2027-01-01", _answer(_atto(ART_11_2027, "20270101", "99999999"))),
    ],
)


def _ref(source_id: str, source_type: str = "article", **metadata: object) -> SourceRef:
    return SourceRef(
        jurisdiction="IT",
        source_code="IT-NORMATTIVA",
        source_id=source_id,
        source_type=source_type,
        metadata=metadata,
    )


def _snapshot(payload: bytes) -> Snapshot:
    return Snapshot(
        id=uuid4(),
        source_code="IT-NORMATTIVA",
        url="https://api.normattiva.it/t/normattiva.api/bff-opendata/v1/api/v1/atto/dettaglio-atto-urn?urn=x",
        http_status=200,
        content_type="application/json",
        content_hash="0" * 64,
        raw_content=payload,
    )


def _parse(payload: bytes, ref: SourceRef):
    snapshot = _snapshot(payload)
    return parse_normattiva(payload, ref, snapshot), snapshot


# ---------------------------------------------------------------------------
# Identifiers
# ---------------------------------------------------------------------------


def test_an_id_is_a_urn_or_the_eli_pair_however_it_is_handed_over():
    assert normalise_id(f" {TUIR} ") == TUIR
    assert normalise_id(f"https://www.normattiva.it/uri-res/N2Ls?{TUIR}~art11!vig=2025-07-01") == f"{TUIR}~art11"
    # A comma or a date in the link is not part of the id: the article is read whole, in every version.
    assert normalise_id(f"{BUDGET_2025}~art1-com4") == f"{BUDGET_2025}~art1"
    assert normalise_id("https://www.normattiva.it/eli/id/2024/12/31/24G00229/sg") == "2024/12/31/24G00229"
    assert normalise_id("2014/01/24/14g00009") == "2014/01/24/14G00009"
    with pytest.raises(ValueError, match="Not a Normattiva id"):
        normalise_id("BOE-A-2006-20764")


def test_a_urn_splits_into_the_act_and_the_part_of_it():
    assert split_urn(f"{TUIR}~art16bis") == (TUIR, "~art16bis")
    assert split_urn(f"{ISEE}:1~art1") == (ISEE, ":1~art1")
    assert split_urn(TUIR) == (TUIR, "")
    assert split_urn("2024/12/31/24G00229") == ("2024/12/31/24G00229", "")


def test_the_api_urn_spells_out_the_type_under_the_authority_stato():
    # The portal links this code as urn:nir:presidente.repubblica:decreto:…, which the API refuses.
    assert canonical_urn("DECRETO DEL PRESIDENTE DELLA REPUBBLICA", date(1986, 12, 22), 917) == TUIR
    assert canonical_urn("DECRETO-LEGGE", date(2023, 5, 4), 48) == "urn:nir:stato:decreto.legge:2023-05-04;48"
    # A ministerial regulation is a plain «DECRETO» there, whichever ministry signed it.
    assert canonical_urn("DECRETO", date(2023, 8, 30), "154") == "urn:nir:stato:decreto:2023-08-30;154"


# ---------------------------------------------------------------------------
# The act page: the article tree
# ---------------------------------------------------------------------------


def test_the_act_page_gives_the_identity_and_the_articles_in_order():
    act = read_act_page(TUIR_PAGE)
    assert act.urn == TUIR
    assert (act.kind, act.adopted, act.number) == ("DECRETO DEL PRESIDENTE DELLA REPUBBLICA", date(1986, 12, 22), 917)
    assert (act.data_gu, act.codice_redazionale) == ("1986-12-31", "086U0917")
    assert act.subtitle == "Approvazione del testo unico delle imposte sui redditi."
    # One entry per article: older versions («agg.24», «orig.») are not articles, and the
    # approving decree's own «1» gives way to the code's article 1, which shares its URN.
    assert [entry["source_id"].removeprefix(TUIR) for entry in act.entries] == [
        "~art1",
        "~art10",
        "~art10bis",
        "~art11",
        "~art25",
        "~art188bis",
    ]
    assert [entry["title"] for entry in act.entries][2] == "art. 10-bis"
    assert [entry["ordinal"] for entry in act.entries] == [1, 2, 3, 4, 5, 6]
    assert act.entries[0]["flag"] == "0"


def test_tree_headings_become_the_trail_above_each_article():
    act = read_act_page(TUIR_PAGE)
    trails = {entry["source_id"].removeprefix(TUIR): entry["containers"] for entry in act.entries}
    assert trails["~art11"] == ["TITOLO I IMPOSTA SUL REDDITO DELLE PERSONE FISICHE", "Capo I DISPOSIZIONI GENERALI"]
    # «Capo II» replaces «Capo I» and keeps the title above it.
    assert trails["~art25"] == ["TITOLO I IMPOSTA SUL REDDITO DELLE PERSONE FISICHE", "Capo II REDDITI FONDIARI"]
    # A new title closes the chapter; its amendment markers are editorial.
    assert trails["~art188bis"] == ["TITOLO IV DISPOSIZIONI VARIE, TRANSITORIE E FINALI"]


def test_a_paged_article_is_one_article_and_account_annexes_are_not_fetched():
    doc, _ = _parse(BUDGET_PAGE, _ref(BUDGET_2025, "instrument"))
    children = doc.metadata["child_refs"]
    assert [child["source_id"].removeprefix(BUDGET_2025) for child in children] == [
        "~art1",
        "~art2",
        ":1~art1",
        ":7~art1",
    ]
    assert children[0]["pages"] == 10  # «1 (commi 901-908)» is its tenth page
    assert children[1]["pages"] == 1
    assert children[2]["annex"] == "Allegato I"
    assert children[3]["annex"] == "Tabelle A e B"
    assert doc.metadata["skipped_annexes"] == ["Quadri generali riassuntivi", "Stati di previsione"]
    assert doc.metadata["urn"] == BUDGET_2025
    assert doc.metadata["codice_redazionale"] == "24G00229"
    assert doc.instruments == []  # the page lists; the text comes from the API


def test_two_annexes_with_one_label_get_two_citations():
    # The loader matches a unit by its citation: «Tabella» twice would be one unit.
    page = BUDGET_PAGE.replace(b"Tabelle A e B", b"Allegato I")
    children = parse_normattiva(page, _ref(BUDGET_2025, "instrument"), _snapshot(page)).metadata["child_refs"]
    assert [child["annex"] for child in children if child["annex"]] == ["Allegato I", "Allegato I (2)"]


def test_expand_carries_what_the_tree_said_to_each_article_fetch():
    doc, _ = _parse(BUDGET_PAGE, _ref("2024/12/31/24G00229", "instrument"))
    work = ItAdapter().expand(doc)
    assert [item.ref.source_id for item in work][:2] == [f"{BUDGET_2025}~art1", f"{BUDGET_2025}~art2"]
    first = work[0].ref
    assert (first.source_type, first.source_code, first.jurisdiction) == ("article", "IT-NORMATTIVA", "IT")
    assert first.metadata == {
        "ordinal": 1,
        "containers": ["PARTE I", "SEZIONE I: MISURE QUANTITATIVE PER LA REALIZZAZIONE DEGLI OBIETTIVI PROGRAMMATICI"],
        "pages": 10,
        "codice_redazionale": "24G00229",
        "data_gu": "2024-12-31",
    }
    assert work[2].ref.metadata["annex"] == "Allegato I"
    assert work[0].reason == f"{BUDGET_2025} contains art. 1"


def test_the_portals_error_page_is_an_error_not_an_empty_act():
    with pytest.raises(ValueError, match="Not a Normattiva act page"):
        parse_normattiva(ERROR_PAGE, _ref(TUIR, "instrument"), _snapshot(ERROR_PAGE))


# ---------------------------------------------------------------------------
# One article's version chain
# ---------------------------------------------------------------------------


def test_an_article_bundle_is_one_unit_with_its_dated_versions():
    doc, snapshot = _parse(ART_11_BUNDLE, _ref(f"{TUIR}~art11", ordinal=13, containers=["TITOLO I", "Capo I"]))
    (instrument,) = doc.instruments
    assert instrument.national_id == TUIR
    assert (instrument.jurisdiction, instrument.source_code) == ("IT", "IT-NORMATTIVA")
    assert instrument.instrument_type == "decreto_del_presidente_della_repubblica"
    assert instrument.title == {
        "it": "DECRETO DEL PRESIDENTE DELLA REPUBBLICA 22 dicembre 1986, n. 917. "
        "Approvazione del testo unico delle imposte sui redditi."
    }
    assert (instrument.adoption_date, instrument.publication_date) == (date(1986, 12, 22), date(1986, 12, 31))
    assert instrument.metadata["normattiva_url"] == f"https://www.normattiva.it/uri-res/N2Ls?{TUIR}"

    (unit,) = instrument.units
    assert (unit.unit_type, unit.path, unit.citation) == ("articolo", "art_11", "TUIR art. 11")
    assert unit.national_id == f"{TUIR}~art11"
    assert unit.ordinal == 13
    assert unit.metadata == {"containers": ["TITOLO I", "Capo I"]}
    # The API's last day in force is inclusive; the schema's upper bound is not.
    assert [(v.valid_from, v.valid_to) for v in unit.versions] == [
        (date(2022, 1, 1), date(2025, 1, 1)),
        (date(2025, 1, 1), date(2026, 1, 1)),
        (date(2026, 1, 1), date(2027, 1, 1)),
        (date(2027, 1, 1), None),
    ]
    assert [v.source_version_id for v in unit.versions][1] == f"{TUIR}~art11@20250101"
    assert all(v.fetch_snapshot_id == snapshot.id for v in unit.versions)
    assert all(v.citation_label == "TUIR art. 11" for v in unit.versions)
    assert [v.status for v in unit.versions][-1] is VersionStatus.REPEALED
    assert {v.status for v in unit.versions[:-1]} == {VersionStatus.IN_FORCE}
    assert all(v.texts[0].lang == "it" for v in unit.versions)


def test_amendment_markers_are_removed_so_a_rate_is_quotable():
    doc, _ = _parse(ART_11_BUNDLE, _ref(f"{TUIR}~art11"))
    first, second, third, last = (v.texts[0] for v in doc.instruments[0].units[0].versions)
    assert first.content.splitlines()[:6] == [
        "Art. 11 (Determinazione dell'imposta)",
        "1. L'imposta lorda è determinata applicando al reddito complessivo, al netto degli oneri deducibili "
        "indicati nell'articolo 10, le seguenti aliquote per scaglioni di reddito:",
        "a) fino a 15.000 euro, 23 per cento;",
        "b) oltre 15.000 euro e fino a 28.000 euro, 25 per cento;",
        "c) oltre 28.000 euro e fino a 50.000 euro, 35 per cento;",
        "d) oltre 50.000 euro, 43 per cento",
    ]
    # Each piece marked on its own, the full stop outside the marker.
    assert (
        "a) fino a 28.000 euro, 23 per cento;\nb) oltre 28.000 euro e fino a 50.000 euro, 35 per cento;"
        in second.content
    )
    assert "c) oltre 50.000 euro, 43 per cento.\n" in second.content
    # A marker in mid-sentence does not break the line or leave a stray space.
    assert "b) oltre 28.000 euro e fino a 50.000 euro, 33 per cento;" in third.content
    assert "articoli 12, 13, 15, 16 e 16-bis nonchè in altre disposizioni di legge." in third.content
    assert last.content == "Art. 11\nPROVVEDIMENTO ABROGATO DAL D.LGS. 19 GIUGNO 2026, N. 117"
    for text in (first, second, third, last):
        assert "((" not in text.content and "))" not in text.content
    # The source's own markup, markers included, stays beside the text.
    assert "((33 per cento))" in third.content_html


@pytest.mark.parametrize(
    ("printed", "law"),
    [
        (
            "b) oltre 28.000 euro e fino a 50.000 euro, ((33 per cento)) ;",
            "b) oltre 28.000 euro e fino a 50.000 euro, 33 per cento;",
        ),
        ("c) ((oltre 50.000 euro, 43 per cento)) .", "c) oltre 50.000 euro, 43 per cento."),
        ("articoli 12, 13, ((15, 16 e 16-bis)) nonchè in altre", "articoli 12, 13, 15, 16 e 16-bis nonchè in altre"),
        ("almeno cinque figli; ((4))", "almeno cinque figli; (4)"),
        (
            "((PROVVEDIMENTO ABROGATO DAL D.LGS. 19 GIUGNO 2026, N. 117 ))",
            "PROVVEDIMENTO ABROGATO DAL D.LGS. 19 GIUGNO 2026, N. 117",
        ),
        ("((1. L'imposta lorda è determinata:", "1. L'imposta lorda è determinata:"),  # the marker closes lines later
        ("articolo 3, comma 1, lettera a) e b)", "articolo 3, comma 1, lettera a) e b)"),  # no marker, untouched
    ],
)
def test_unmark_gives_the_sentence_as_the_law_reads(printed, law):
    assert unmark(printed) == law


def test_update_notes_stay_in_the_text_without_the_dashed_rule():
    doc, _ = _parse(ART_11_BUNDLE, _ref(f"{TUIR}~art11"))
    lines = doc.instruments[0].units[0].versions[0].texts[0].content.splitlines()
    assert lines[-2] == "AGGIORNAMENTO (133)"
    assert lines[-1] == (
        "La L. 24 dicembre 2007, n. 244 ha disposto (con l'art. 1, comma 14) che \"La disposizione di cui al "
        "comma 13 si applica a decorrere dal periodo d'imposta in corso al 31 dicembre 2007\"."
    )
    assert not any(line.startswith("---") for line in lines)


def test_an_article_asked_for_before_it_existed_starts_at_its_first_real_version():
    urn = f"{TUIR}~art16ter"
    payload = _bundle(
        urn,
        [
            ("2022-01-01", _answer(_atto(NOT_YET, "0", "20241231"))),
            (
                "2025-01-01",
                _answer(
                    _atto(
                        ART_11_2026.replace("art_11", "art_16-ter").replace("Art. 11", "Art. 16-ter"),
                        "20250101",
                        "20261231",
                    )
                ),
            ),
        ],
    )
    doc, _ = _parse(payload, _ref(urn))
    (unit,) = doc.instruments[0].units
    assert (unit.path, unit.citation) == ("art_16_ter", "TUIR art. 16-ter")
    assert [(v.valid_from, v.valid_to) for v in unit.versions] == [(date(2025, 1, 1), date(2027, 1, 1))]
    assert "NON ANCORA ESISTENTE" not in unit.versions[0].texts[0].content


def test_an_article_the_api_does_not_know_yields_nothing():
    urn = f"{TUIR}~art999"
    payload = json.dumps(
        {
            "urn": urn,
            "responses": [{"urn": f"{urn}!vig=2022-01-01", "status": 404, "body": {"message": "", "code": None}}],
        }
    ).encode()
    doc, _ = _parse(payload, _ref(urn))
    assert doc.instruments == []
    assert doc.metadata["not_found"] is True


def test_a_payload_that_is_not_a_bundle_is_refused():
    with pytest.raises(ValueError, match="article bundle"):
        parse_normattiva(b'{"data": {}}', _ref(f"{TUIR}~art11"), _snapshot(b"{}"))


# ---------------------------------------------------------------------------
# Annexes, tables
# ---------------------------------------------------------------------------

# D.P.C.M. 159/2013, allegato 1 (ISEE's equivalence scale), in force from 1 January 2026.
ANNEX_HTML = """<div class="bodyTesto">
        <h2 class="preamble-title-akn"></h2>
        <h2 class="preamble-end-akn"></h2>
        <span class="attachment-just-text"> Allegato 1
            <br>

            <br>
             Scala di equivalenza
            <br>
             (articolo 1, comma 1, lett. c)
            <br>

            <br>
             I parametri della scala di equivalenza corrispondenti al numero di componenti il nucleo familiare, come definito ai sensi dell'articolo 3, del presente decreto, sono i seguenti:
            <br>
             </span><span class="table-akn">
            <table class="table-formatted-akn">
                <tr class="table-formatted-akn">
                    <td class="table-formatted-akn">Numero componenti </td><td class="table-formatted-akn">Parametro </td>
                </tr>
                <tr class="table-formatted-akn">
                    <td class="table-formatted-akn">1 </td><td class="table-formatted-akn">1,00 </td>
                </tr>
                <tr class="table-formatted-akn">
                    <td class="table-formatted-akn">2 </td><td class="table-formatted-akn">1,57 </td>
                </tr>
                <tr class="table-formatted-akn">
                    <td class="table-formatted-akn">5 </td><td class="table-formatted-akn">2,85 </td>
                </tr>
            </table>
        </span><span class="attachment-just-text">
            <br>

            <br>
             Il parametro della scala di equivalenza &egrave; incrementato di 0,35 per ogni ulteriore componente.
            <br>
             a) 0,2 in caso di nuclei familiari con tre figli, 0,35 in caso di quattro figli, 0,5 in caso di almeno cinque figli;
            <div class="ins-akn" eId="ins_1">((4))</div>

            <br>

        </span>
        <div class="art_aggiornamento-akn">
            <div class="art_aggiornamento_separator-akn">--------------</div>
            <div class="art_aggiornamento_title-akn">AGGIORNAMENTO (4)</div>
            <div class="art_aggiornamento_testo-akn">
                <br>
                 La <a href="http://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:legge:2025-12-30;199" target="_blank">L. 30 dicembre 2025, n. 199</a> ha disposto (con l'art. 1, comma 208, alinea) che "la soglia di cui all'articolo 5, comma 2, quarto periodo, &egrave; innalzata a 91.500 euro".
            </div>
        </div>
    </div>"""

_ISEE_FIELDS = {
    "titolo": "DECRETO DEL PRESIDENTE DEL CONSIGLIO DEI MINISTRI 5 dicembre 2013, n. 159",
    "sottoTitolo": "Regolamento concernente la revisione delle  modalita'  di  determinazione\ne i campi di applicazione dell'Indicatore della  situazione  economica\nequivalente (ISEE). (14G00009) \n",
    "tipoProvvedimentoDescrizione": "DECRETO DEL PRESIDENTE DEL CONSIGLIO DEI MINISTRI",
    "tipoProvvedimentoCodice": "PCM_DPC",
    "annoProvvedimento": 2013,
    "meseProvvedimento": 12,
    "giornoProvvedimento": 5,
    "numeroProvvedimento": 159,
    "annoGU": 2014,
    "meseGU": 1,
    "giornoGU": 24,
    "numeroGU": 19,
}


def test_an_annex_is_a_unit_and_its_table_rows_stay_on_one_line():
    urn = f"{ISEE}:1~art1"
    payload = _bundle(urn, [("2026-01-01", _answer(_atto(ANNEX_HTML, "20260101", "99999999", **_ISEE_FIELDS)))])
    doc, _ = _parse(
        payload, _ref(urn, annex="Allegato 1", ordinal=16, codice_redazionale="14G00009", data_gu="2014-01-24")
    )
    (instrument,) = doc.instruments
    assert instrument.national_id == ISEE
    assert instrument.instrument_type == "decreto_del_presidente_del_consiglio_dei_ministri"
    # Secondary legislation is cited by its abbreviated type, number and year.
    (unit,) = instrument.units
    assert (unit.unit_type, unit.path, unit.citation) == ("allegato", "all_1", "D.P.C.M. 159/2013 allegato 1")
    assert unit.national_id == urn
    lines = unit.versions[0].texts[0].content.splitlines()
    assert lines[:3] == ["Allegato 1", "Scala di equivalenza", "(articolo 1, comma 1, lett. c)"]
    assert lines[4:8] == ["Numero componenti | Parametro", "1 | 1,00", "2 | 1,57", "5 | 2,85"]
    # A marked note reference keeps its own parentheses.
    assert lines[9].endswith("0,5 in caso di almeno cinque figli; (4)")
    assert lines[10] == "AGGIORNAMENTO (4)"
    assert unit.versions[0].valid_to is None
    # The codice redazionale and the Gazzetta date make the ELI.
    assert instrument.eli == "https://www.normattiva.it/eli/id/2014/01/24/14G00009/CONSOLIDATED"
    assert instrument.metadata["eli_id"] == "2014/01/24/14G00009"
    assert instrument.title["it"].endswith("equivalente (ISEE).")  # no «(14G00009)», no line breaks
    assert "  " not in instrument.title["it"]


def test_an_annex_too_long_to_be_a_rule_is_left_out():
    urn = f"{ISEE}:2~art1"
    register = ANNEX_HTML.replace("Scala di equivalenza", "Elenco " + "voce di bilancio; " * 9000)
    payload = _bundle(urn, [("2022-01-01", _answer(_atto(register, "20140208", "99999999", **_ISEE_FIELDS)))])
    doc, _ = _parse(payload, _ref(urn, annex="Allegato 2"))
    assert doc.instruments == []


# ---------------------------------------------------------------------------
# A budget law's article 1: paged, one unit per comma
# ---------------------------------------------------------------------------

_BUDGET_FIELDS = {
    "titolo": "LEGGE 30 dicembre 2024, n. 207",
    "sottoTitolo": "Bilancio di previsione dello Stato  per  l'anno  finanziario  2025  e\nbilancio pluriennale per il triennio 2025-2027. (24G00229) \n",
    "tipoProvvedimentoDescrizione": "LEGGE",
    "tipoProvvedimentoCodice": "PLE",
    "annoProvvedimento": 2024,
    "meseProvvedimento": 12,
    "giornoProvvedimento": 30,
    "numeroProvvedimento": 207,
    "annoGU": 2024,
    "meseGU": 12,
    "giornoGU": 31,
    "numeroGU": 305,
}

_COMMA_4 = """
            <div class="art-comma-div-akn">
                <div>
                    <div class="pointedList-first-akn">
                        <span class="comma-num-akn">4. </span>Ai titolari di reddito di lavoro dipendente che hanno un reddito complessivo non superiore a 20.000 euro &egrave; riconosciuta una somma, determinata applicando al reddito di lavoro dipendente del contribuente la percentuale corrispondente di seguito indicata:
                        <br>

                    </div>
                    <div class="pointedList-rest-akn">
                        a) 7,1 per cento, se il reddito di lavoro dipendente non &egrave; superiore a 8.500 euro;
                        <br>

                    </div>
                    <div class="pointedList-rest-akn">
                        b) 5,3 per cento, se il reddito di lavoro dipendente &egrave; superiore a 8.500 euro ma non a 15.000 euro;
                        <br>

                    </div>
                    <div class="pointedList-rest-akn">
                        c) 4,8 per cento, se il reddito di lavoro dipendente &egrave; superiore a 15.000 euro.
                        <br>

                    </div>
                </div>
            </div>"""

_COMMA_5 = """
            <div class="art-comma-div-akn">
                <span class="comma-num-akn">5. </span><span class="art_text_in_comma">Ai soli fini dell'individuazione della percentuale applicabile ai sensi del comma 4 il reddito di lavoro dipendente &egrave; rapportato all'intero anno. {note}
                    <br>

                </span>
            </div>"""

_COMMA_100 = """
            <div class="art-comma-div-akn">
                <span class="comma-num-akn">100. </span><span class="art_text_in_comma">Al primo periodo del <a href="http://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:legge:2023-12-30;213~art1-com238" target="_blank">comma 238 dell'articolo 1 della legge 30 dicembre 2023, n. 213</a>, dopo le parole: &laquo;di 200 euro per ogni mese lavorato,&raquo; sono inserite le seguenti: &laquo;raddoppiabili in caso di omesso pagamento o comunicazione,&raquo;.
                    <br>

                </span>
            </div>"""


def _budget_article(*, comma_5_note: str = "", extra: str = "", notes: str = "") -> str:
    """Article 1 of L. 207/2024, first page, cut down to four of its hundred commi."""
    return (
        """<div class="bodyTesto">
        <div class="preamble-before-title-akn">La Camera dei deputati ed il Senato della Repubblica hanno approvato;</div>
        <h2 class="preamble-title-akn">IL PRESIDENTE DELLA REPUBBLICA</h2>
        <h2 class="preamble-end-akn">Promulga</h2>
        <p class="formula-introduttiva"> la seguente legge:</p>
        <h2 class="article-num-akn" id="art_1">Art. 1</h2>
        <div class="article-heading-akn">Risultati differenziali. Norme in materia di entrata e di spesa e altre disposizioni. Fondi speciali</div>
        <div class="art-commi-div-akn">"""
        + _COMMA_4
        + _COMMA_5.format(note=comma_5_note)
        + extra
        + _COMMA_100
        + "\n        </div>"
        + notes
        + "\n    </div>"
    )


_REPUBLICATION = {
    **_BUDGET_FIELDS,
    "sottoTitolo": "Ripubblicazione del testo della  legge  30  dicembre  2024,  n.  207,\nrecante: «Bilancio di previsione dello Stato per  l'anno  finanziario\n2025 e bilancio pluriennale per  il  triennio  2025-2027»,  corredato\ndelle relative note. (25A00110) \n",
    "annoGU": 2025,
    "meseGU": 1,
    "giornoGU": 20,
    "numeroGU": 15,
}

_COMMA_5_BIS = """
            <div class="art-comma-div-akn">
                <span class="comma-num-akn">5-bis. </span><span class="art_text_in_comma">
                    <div class="ins-akn" eId="ins_1">((Le disposizioni del comma 4 si applicano anche ai redditi assimilati.))</div>
                </span>
            </div>"""

_NOTE_7 = """
        <div class="art_aggiornamento-akn">
            <div class="art_aggiornamento_separator-akn">-------------</div>
            <div class="art_aggiornamento_title-akn">AGGIORNAMENTO (7)</div>
            <div class="art_aggiornamento_testo-akn">
                <br>
                 Il D.L. 14 marzo 2025, n. 25 ha disposto (con l'art. 2, comma 1) che la presente modifica si applica dal 1&deg; luglio 2025.
            </div>
        </div>"""


def _budget_bundle() -> bytes:
    """Three consecutive versions of the article; only comma 5 and a new 5-bis move.

    Each answer is a ``lista``: the law shares its URN with its republication
    «corredato delle relative note», which the API returns first.
    """
    urn = f"{BUDGET_2025}~art1"
    republication = _atto(
        '<div class="bodyTesto"><h2 class="preamble-title-akn">Avvertenza:</h2></div>',
        "0",
        "99999999",
        **_REPUBLICATION,
    )

    def answer(html: str, start: str, end: str) -> dict:
        return _answer(lista=[republication, _atto(html, start, end, **_BUDGET_FIELDS)])

    not_yet = (
        '<div class="bodyTesto"><span class="art-just-text-akn">Art. 1 NON ANCORA ESISTENTE O VIGENTE</span></div>'
    )
    return _bundle(
        urn,
        [
            ("2022-01-01", answer(not_yet, "0", "20241231")),
            ("2025-01-01", answer(_budget_article(), "20250101", "20250314")),
            ("2025-03-15", answer(_budget_article(), "20250315", "20250630")),
            (
                "2025-07-01",
                answer(
                    _budget_article(comma_5_note="((7))", extra=_COMMA_5_BIS, notes=_NOTE_7), "20250701", "99999999"
                ),
            ),
        ],
    )


def _budget_ref() -> SourceRef:
    return _ref(f"{BUDGET_2025}~art1", ordinal=1, pages=10, data_gu="2024-12-31", codice_redazionale="24G00229")


def test_the_act_is_picked_out_of_an_ambiguous_answer_by_its_gazette_date():
    body = json.loads(_budget_bundle())["responses"][1]["body"]
    assert select_document(body, "2024-12-31")["numeroGU"] == 305
    assert select_document(body, "2025-01-20")["numeroGU"] == 15
    # Without the date, the republication «corredato delle relative note» is not the act.
    assert select_document(body)["numeroGU"] == 305
    assert select_document({"message": "", "code": None}) is None


def test_a_paged_article_is_loaded_one_unit_per_comma():
    doc, snapshot = _parse(_budget_bundle(), _budget_ref())
    (instrument,) = doc.instruments
    assert instrument.national_id == BUDGET_2025
    assert instrument.title == {
        "it": "LEGGE 30 dicembre 2024, n. 207. Bilancio di previsione dello Stato per l'anno finanziario 2025 "
        "e bilancio pluriennale per il triennio 2025-2027."
    }
    holder, *commi = instrument.units
    assert (holder.citation, holder.path, holder.is_container, holder.versions) == (
        "L. 207/2024 art. 1",
        "art_1",
        True,
        [],
    )
    assert holder.national_id == f"{BUDGET_2025}~art1"
    # The API serves the first hundred commi of ten pages: said on the unit, not hidden.
    assert holder.metadata == {"paged_article": True, "pages": 10, "commi_held": "1-100", "truncated": True}
    assert [unit.citation for unit in commi] == [
        "L. 207/2024 art. 1, comma 4",
        "L. 207/2024 art. 1, comma 5",
        "L. 207/2024 art. 1, comma 5-bis",
        "L. 207/2024 art. 1, comma 100",
    ]
    assert [unit.path for unit in commi] == ["art_1.com_4", "art_1.com_5", "art_1.com_5_bis", "art_1.com_100"]
    assert {unit.parent_path for unit in commi} == {"art_1"}
    assert {unit.unit_type for unit in commi} == {"comma"}
    assert commi[2].national_id == f"{BUDGET_2025}~art1-com5bis"
    assert all(version.fetch_snapshot_id == snapshot.id for unit in commi for version in unit.versions)
    assert commi[0].versions[0].texts[0].content.splitlines() == [
        "4. Ai titolari di reddito di lavoro dipendente che hanno un reddito complessivo non superiore a 20.000 euro "
        "è riconosciuta una somma, determinata applicando al reddito di lavoro dipendente del contribuente la "
        "percentuale corrispondente di seguito indicata:",
        "a) 7,1 per cento, se il reddito di lavoro dipendente non è superiore a 8.500 euro;",
        "b) 5,3 per cento, se il reddito di lavoro dipendente è superiore a 8.500 euro ma non a 15.000 euro;",
        "c) 4,8 per cento, se il reddito di lavoro dipendente è superiore a 15.000 euro.",
    ]


def test_an_untouched_comma_has_one_version_across_the_articles_versions():
    """The article has three versions; comma 4 never changed, so it has one."""
    doc, _ = _parse(_budget_bundle(), _budget_ref())
    by_citation = {unit.citation.rsplit(" ", 1)[-1]: unit for unit in doc.instruments[0].units[1:]}
    assert [(v.valid_from, v.valid_to) for v in by_citation["4"].versions] == [(date(2025, 1, 1), None)]
    assert [(v.valid_from, v.valid_to) for v in by_citation["100"].versions] == [(date(2025, 1, 1), None)]
    # Comma 5 changed on 1 July 2025: two versions, the first closed where the second starts.
    assert [(v.valid_from, v.valid_to) for v in by_citation["5"].versions] == [
        (date(2025, 1, 1), date(2025, 7, 1)),
        (date(2025, 7, 1), None),
    ]
    assert by_citation["5"].versions[1].source_version_id == f"{BUDGET_2025}~art1-com5@20250701"
    # Its update note travels with the comma that refers to it, and with no other.
    assert by_citation["5"].versions[1].texts[0].content.splitlines()[1] == "AGGIORNAMENTO (7)"
    assert "AGGIORNAMENTO" not in by_citation["4"].versions[0].texts[0].content
    # A comma inserted later starts when it first appears.
    assert [(v.valid_from, v.valid_to) for v in by_citation["5-bis"].versions] == [(date(2025, 7, 1), None)]
    assert by_citation["5-bis"].versions[0].texts[0].content == (
        "5-bis. Le disposizioni del comma 4 si applicano anche ai redditi assimilati."
    )


def test_the_preamble_attached_to_article_1_is_not_part_of_it():
    rendered = render_article(_budget_article())
    assert rendered.lines[0] == (
        "Art. 1 Risultati differenziali. Norme in materia di entrata e di spesa e altre disposizioni. Fondi speciali"
    )
    assert "Promulga" not in rendered.text()
    assert rendered.commi() == ["4", "5", "100"]
    assert rendered.is_paged()
    assert not render_article(ART_11_2026).is_paged()


# ---------------------------------------------------------------------------
# A code filed as an annex of the decree that approves it
# ---------------------------------------------------------------------------

NEW_CODE = "urn:nir:stato:decreto.legislativo:2026-06-19;117"
_N = {"codiceRedazionale": "26G00131", "dataPubblicazioneGazzetta": "2026-07-03", "flagTipoArticolo": 1}

# D.Lgs. 117/2026, the income tax code in force from 2027: the decree has one
# article of its own, and the code is its annex 1, whose parts are «art. 1»,
# «art. 2» … and, after the last article, the code's own annexes.
NEW_CODE_PAGE = f"""<html><head><title>DECRETO LEGISLATIVO 19 giugno 2026, n. 117 - Normattiva</title></head><body>
<a href="/atto/caricaDettaglioAtto?atto.dataPubblicazioneGazzetta=2026-07-03&atto.codiceRedazionale=26G00131">x</a>
<div id="titoloAtto"><h2>DECRETO LEGISLATIVO 19 giugno 2026, n. 117</h2></div>
<h3>Testo unico delle disposizioni legislative in materia di imposte sui redditi. (26G00131)</h3>
<div id="albero">
<ul><li class="box_articoli"><span>Articoli</span></li><li><img src="/images/albero_atto/link_v2.png" title="elemento grafico"/>{
    _link("1", codiceRedazionale="26G00131", dataPubblicazioneGazzetta="2026-07-03", idGruppo=0)
}</li></ul>
<div class="allegati_lista"> <ul> <li class="box_articoli"> <span>Allegati</span> </li> </ul>
<ul><li class="box_allegati"><span>Testo unico imposte sui redditi</span></li><li class="condiv singolo_risultato_collapse"><div class="collapse-div text-center"><div class="collapse-header"><a class="" data-toggle="collapse" data-target="#coll_1" aria-expanded="true" aria-controls="coll_1">PARTE I</a></div><span class="snippets"><div id="coll_1" class="collapse show">Regime ordinario<br/> <br/>TITOLO I<br/>Imposta sul reddito delle persone fisiche<br/> <br/>Capo I<br/>Disposizioni generali</div></span></div></li><li><img src="/images/albero_atto/link_v2.png" title="elemento grafico"/>{
    _link("art. 1", **_N)
}</li><li><img src="/images/albero_atto/link_v2.png" title="elemento grafico"/>{
    _link("art. 11", idArticolo=11, **_N)
}</li><li><img src="/images/albero_atto/link_v2.png" title="elemento grafico"/>{
    _link("Allegato D", idGruppo=75, idArticolo=381, **_N)
}</li></ul></div>
</div>
</body></html>
""".encode()

NEW_ART_11 = """<div class="bodyTesto">
        <h2 class="preamble-title-akn"></h2>
        <h2 class="preamble-end-akn"></h2>
        <span class="attachment-just-text"> ART. 11
            <br>
             Determinazione dell'imposta
            <br>
            (<a href="http://www.normattiva.it/uri-res/N2Ls?urn:nir:presidente.repubblica:decreto:1986-12-22;917~art11" target="_blank">articolo 11 decreto del Presidente della Repubblica 22 dicembre 1986, n. 917</a>)
            <br>

            <br>
            1. L'imposta lorda &egrave; determinata applicando al reddito complessivo, al netto degli oneri deducibili indicati nell'articolo 10, le seguenti aliquote per scaglioni di reddito:
            <br>
            a) fino a euro 28.000, 23 per cento;
            <br>
            b) oltre euro 28.000 e fino a euro 50.000, 33 per cento;
            <br>
            c) oltre euro 50.000, 43 per cento.
            <br>
        </span>
    </div>"""

NEW_NOT_YET = """<div class="bodyTesto">
        <span class="attachment-just-text"> Testo unico imposte sui redditi-art. 11
            <br>
             NON ANCORA ESISTENTE O VIGENTE
            <br>
        </span>
    </div>"""

_NEW_FIELDS = {
    "titolo": "DECRETO LEGISLATIVO 19 giugno 2026, n. 117",
    "sottoTitolo": "Testo unico delle disposizioni legislative in materia di imposte  sui\nredditi. (26G00131) \n",
    "tipoProvvedimentoDescrizione": "DECRETO LEGISLATIVO",
    "tipoProvvedimentoCodice": "PLL",
    "annoProvvedimento": 2026,
    "meseProvvedimento": 6,
    "giornoProvvedimento": 19,
    "numeroProvvedimento": 117,
    "annoGU": 2026,
    "meseGU": 7,
    "giornoGU": 3,
    "numeroGU": 152,
}


def test_a_code_annexed_to_its_decree_lists_its_articles_as_parts_of_the_annex():
    act = read_act_page(NEW_CODE_PAGE)
    assert [entry["source_id"].removeprefix(NEW_CODE) for entry in act.entries] == [
        "~art1",  # the decree's own article
        ":1~art1",  # the code's article 1
        ":1~art11",
        ":1~art381",  # an annex of the code, by its position in the annex
    ]
    assert [entry["title"] for entry in act.entries] == [
        "art. 1",
        "Testo unico imposte sui redditi, art. 1",
        "Testo unico imposte sui redditi, art. 11",
        "Testo unico imposte sui redditi, Allegato D",
    ]
    # The headings inside the annex are the code's own structure.
    assert act.entries[2]["containers"] == [
        "PARTE I Regime ordinario",
        "TITOLO I Imposta sul reddito delle persone fisiche",
        "Capo I Disposizioni generali",
    ]
    assert act.entries[0]["containers"] == []
    assert [entry.get("annex_article", False) for entry in act.entries] == [False, True, True, False]


def _new_code_bundle(**fields: object) -> bytes:
    identity = {**_NEW_FIELDS, **fields}
    return _bundle(
        f"{NEW_CODE}:1~art11",
        [
            ("2022-01-01", _answer(_atto(NEW_NOT_YET, "0", "20260703", **identity))),
            ("2026-07-04", _answer(_atto(NEW_ART_11, "20260704", "99999999", **identity))),
        ],
    )


def test_an_article_of_an_annexed_code_is_an_article_cited_by_the_codes_label():
    ref = _ref(f"{NEW_CODE}:1~art11", annex="Testo unico imposte sui redditi", ordinal=12)
    doc, _ = _parse(_new_code_bundle(), ref)
    (unit,) = doc.instruments[0].units
    assert doc.instruments[0].national_id == NEW_CODE
    assert (unit.unit_type, unit.path, unit.citation) == ("articolo", "all_1.art_11", "TUIR 2026 art. 11")
    assert unit.national_id == f"{NEW_CODE}:1~art11"
    assert unit.metadata == {"annex": "Testo unico imposte sui redditi"}
    # In force (vigenza) from the day after publication; it applies from 2027, which its text says.
    assert [(v.valid_from, v.valid_to) for v in unit.versions] == [(date(2026, 7, 4), None)]
    assert unit.versions[0].texts[0].content.splitlines()[:6] == [
        "ART. 11",
        "Determinazione dell'imposta",
        "(articolo 11 decreto del Presidente della Repubblica 22 dicembre 1986, n. 917)",
        "1. L'imposta lorda è determinata applicando al reddito complessivo, al netto degli oneri deducibili "
        "indicati nell'articolo 10, le seguenti aliquote per scaglioni di reddito:",
        "a) fino a euro 28.000, 23 per cento;",
        "b) oltre euro 28.000 e fino a euro 50.000, 33 per cento;",
    ]
    # The same citation without the tree: a direct fetch of the article does not know the annex's name.
    direct, _ = _parse(_new_code_bundle(), _ref(f"{NEW_CODE}:1~art11"))
    assert direct.instruments[0].units[0].citation == "TUIR 2026 art. 11"


def test_the_first_article_of_an_annexed_code_comes_after_the_codes_title():
    # …;117:1~art1 opens «TESTO UNICO DELLE IMPOSTE SUI REDDITI», then «ART. 1»: still an article, not an annex.
    titled = NEW_ART_11.replace(" ART. 11", " TESTO UNICO DELLE IMPOSTE SUI REDDITI\n<br>\n ART. 11")
    payload = _bundle(
        f"{NEW_CODE}:1~art11", [("2026-07-04", _answer(_atto(titled, "20260704", "99999999", **_NEW_FIELDS)))]
    )
    (unit,) = _parse(payload, _ref(f"{NEW_CODE}:1~art11"))[0].instruments[0].units
    assert (unit.unit_type, unit.citation) == ("articolo", "TUIR 2026 art. 11")
    assert unit.versions[0].texts[0].content.splitlines()[:2] == ["TESTO UNICO DELLE IMPOSTE SUI REDDITI", "ART. 11"]
    # A text that merely mentions an article is not one.
    assert not render_article(ANNEX_HTML).is_article()
    # What the tree said is enough on its own.
    plain = NEW_ART_11.replace(" ART. 11 ", " Disposizioni finali ")
    payload = _bundle(
        f"{NEW_CODE}:1~art11", [("2026-07-04", _answer(_atto(plain, "20260704", "99999999", **_NEW_FIELDS)))]
    )
    (unit,) = _parse(payload, _ref(f"{NEW_CODE}:1~art11", annex_article=True))[0].instruments[0].units
    assert unit.citation == "TUIR 2026 art. 11"


def test_an_annexed_article_of_an_unlisted_act_is_cited_by_the_annex_ordinal():
    urn = "urn:nir:stato:decreto.legislativo:2030-01-15;7"
    payload = _new_code_bundle(
        annoProvvedimento=2030, meseProvvedimento=1, giornoProvvedimento=15, numeroProvvedimento=7
    )
    doc, _ = _parse(payload, _ref(f"{urn}:1~art11", annex="Codice di prova"))
    (unit,) = doc.instruments[0].units
    assert unit.citation == "D.Lgs. 7/2030 allegato 1 art. 11"
    assert unit.metadata == {"annex": "Codice di prova"}


# ---------------------------------------------------------------------------
# Resolver, canaries, adapter
# ---------------------------------------------------------------------------


def _resolve(citation: str) -> SourceRef:
    (ref,) = ItResolver().resolve(CitationRef(jurisdiction="IT", citation=citation), date(2025, 7, 1))
    return ref


def test_a_citation_naming_an_article_resolves_to_that_article():
    ref = _resolve("TUIR art. 11")
    assert (ref.source_id, ref.source_type, ref.source_code) == (f"{TUIR}~art11", "article", "IT-NORMATTIVA")
    assert ref.metadata == {"as_of": "2025-07-01", "citation": "TUIR art. 11"}
    assert _resolve("testo unico delle imposte sui redditi, articolo 16-bis").source_id == f"{TUIR}~art16bis"
    assert _resolve("D.P.C.M. 159/2013 allegato 1").source_id == f"{ISEE}:1~art1"
    # A comma is not a fetchable part: the article is, and holds it.
    assert _resolve("L. 207/2024 art. 1, comma 4").source_id == f"{BUDGET_2025}~art1"


def test_a_citation_naming_no_article_resolves_to_the_act():
    ref = _resolve("TUIR")
    assert (ref.source_id, ref.source_type) == (TUIR, "instrument")
    assert _resolve(f"{BUDGET_2025}").source_id == BUDGET_2025


def test_the_two_income_tax_codes_are_told_apart_by_their_labels():
    assert _resolve("TUIR art. 11").source_id == f"{TUIR}~art11"
    # The 2026 code is annex 1 of its decree: its articles are that annex's.
    assert _resolve("TUIR 2026 art. 11").source_id == f"{NEW_CODE}:1~art11"
    assert _resolve("D.Lgs. 117/2026 art. 13").source_id == f"{NEW_CODE}:1~art13"
    assert (_resolve("TUIR 2026").source_id, _resolve("TUIR 2026").source_type) == (NEW_CODE, "instrument")


def test_a_dated_citation_needs_no_lookup_the_urn_is_type_date_and_number():
    assert _resolve("legge 30 dicembre 2024, n. 207, art. 1").source_id == f"{BUDGET_2025}~art1"
    assert (
        _resolve("decreto legislativo 4 marzo 2015, n. 22").source_id
        == "urn:nir:stato:decreto.legislativo:2015-03-04;22"
    )
    assert _resolve("D.L. 4 maggio 2023, n. 48 art. 2").source_id == "urn:nir:stato:decreto.legge:2023-05-04;48~art2"
    assert _resolve("D.M. 30 agosto 2023, n. 154").source_id == "urn:nir:stato:decreto:2023-08-30;154"


def test_a_short_citation_of_an_unknown_act_says_how_to_find_its_date():
    with pytest.raises(ValueError, match="without a date") as error:
        _resolve("D.Lgs. 81/2015 art. 1")
    assert "ricerca/avanzata" in str(error.value)
    assert "'denominazioneAtto': 'DECRETO LEGISLATIVO'" in str(error.value)
    with pytest.raises(ValueError, match="Unknown IT act"):
        _resolve("la riforma fiscale")


def test_canaries_cover_every_system_year_and_name_resolvable_citations():
    facts = ItAdapter().canary_facts()
    years = {year for fact in facts for year in range(2022, 2027) if f"System year {year}" in fact.reason}
    assert years == {2022, 2023, 2024, 2025, 2026}
    for fact in facts:
        assert _resolve(fact.citation).source_type == "article"
    assert max(fact.assert_latest_start_gte for fact in facts if fact.citation == "TUIR art. 11") == date(2026, 1, 1)


def test_adapter_constructs_with_no_arguments_and_names_its_source():
    adapter = ItAdapter()
    assert (adapter.jurisdiction, adapter.default_source_code) == ("IT", "IT-NORMATTIVA")
    assert adapter.source_code_for(TUIR) == "IT-NORMATTIVA"
    assert adapter.url_source is IT_URL_SOURCE
    assert dict(adapter.contributed_kinds)["other"].value == "other"


@pytest.mark.parametrize(
    ("url", "national_id", "resolved_by"),
    [
        (f"https://www.normattiva.it/uri-res/N2Ls?{TUIR}", TUIR, "url"),
        (f"https://www.normattiva.it/uri-res/N2Ls?{TUIR}~art11!vig=2025-07-01", f"{TUIR}~art11", "url"),
        (f"http://www.normattiva.it/uri-res/N2Ls?{BUDGET_2025}~art1-com4", f"{BUDGET_2025}~art1", "url"),
        (f"https://www.normattiva.it/uri-res/N2Ls?{ISEE}:1~art1", f"{ISEE}:1~art1", "url"),
        ("https://www.normattiva.it/eli/id/2024/12/31/24G00229/CONSOLIDATED/20250701", "2024/12/31/24G00229", "url"),
        (
            "https://www.normattiva.it/atto/caricaDettaglioAtto?atto.dataPubblicazioneGazzetta=1986-12-31"
            "&atto.codiceRedazionale=086U0917&atto.articolo.numero=0",
            "1986/12/31/086U0917",
            "url_query",
        ),
    ],
)
def test_a_pasted_normattiva_url_routes_to_the_adapter(url, national_id, resolved_by):
    outcome = route_url(url, sources={"IT": IT_URL_SOURCE})
    assert (outcome.kind, outcome.jurisdiction, outcome.national_id) == ("adapter", "IT", national_id)
    assert outcome.resolved_by == resolved_by
    # What the router hands over is what the adapter accepts.
    assert normalise_id(outcome.national_id) == national_id


def test_a_normattiva_page_that_names_no_act_is_refused_and_the_gazette_is_left_alone():
    outcome = route_url("https://www.normattiva.it/ricerca/avanzata", sources={"IT": IT_URL_SOURCE})
    assert outcome.kind == "refused"
    assert "permalink" in outcome.hint
    # The Gazzetta prints what Normattiva does not hold (unnumbered decrees): a
    # reviewer must stay free to contribute those as documents.
    gazette = route_url("https://www.gazzettaufficiale.it/eli/id/2024/12/31/24A06543/sg", sources={"IT": IT_URL_SOURCE})
    assert gazette.kind == "contributed"
