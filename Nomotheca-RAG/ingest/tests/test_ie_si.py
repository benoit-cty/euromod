"""Irish statutory instruments (eISB print HTML, as made): no network."""

import uuid
from datetime import date

from nomotheca_ingest.core.ir import CitationRef, Snapshot, SourceRef
from nomotheca_ingest.countries.ie.adapter import IE_URL_SOURCE
from nomotheca_ingest.countries.ie.fetcher import url_for_ref
from nomotheca_ingest.countries.ie.resolver import IeResolver
from nomotheca_ingest.countries.ie.si import parse_si

P = '<tr><td></td><td></td><td valign="top"><p style="display:block;{style}">{text}</p>'
PAGE = (
    "<html><head><title>S.I. No. 9/2025 - Social Welfare (Income Limit) Regulations 2025</title></head><body>"
    '<div class="act-content" id="act"><table>'
    + P.format(style="text-align:center;", text="ARRANGEMENT OF ARTICLES")
    + P.format(style="", text="1. Citation.")
    + P.format(style="", text="2. Commencement.")
    + P.format(
        style="",
        text="I, A MINISTER, in exercise of the powers conferred on me, hereby make the following Regulations:",
    )
    + P.format(
        style="", text="1. These Regulations may be cited as the Social Welfare (Income Limit) Regulations 2025."
    )
    + P.format(style="", text="2. These Regulations come into operation on the 1st day of January 2025.")
    + P.format(style="", text="Income limit")
    + P.format(style="", text="3. (1) The weekly income limit is &euro;400.")
    + P.format(style="", text="1. a numbered item that opens nothing")
    + P.format(style="text-align:center;", text="SCHEDULE 1")
    + '<tr><td></td><td></td><td><table class="t1"><tr><td><p>Income</p></td><td><p>Increase</p></td></tr>'
    "<tr><td><p>Up to &euro;100.00</p></td><td><p>123.30</p></td></tr></table>"
    + P.format(style="", text="GIVEN under my Official Seal,")
    + P.format(style="", text="18 December, 2024.")
    + P.format(style="text-align:center;", text="EXPLANATORY NOTE")
    + P.format(style="", text="These Regulations raise the limit to &euro;999.")
    + "<!--End Content--></table></div></body></html>"
).encode()


def _parse():
    ref = SourceRef(jurisdiction="IE", source_code="IE-EISB", source_id="2025/si/9", source_type="statutory_instrument")
    snapshot = Snapshot(
        id=uuid.uuid4(),
        source_code="IE-EISB",
        url="https://www.irishstatutebook.ie/x",
        content_hash="x",
        raw_content=PAGE,
    )
    return parse_si(PAGE, ref, snapshot).instruments[0]


def test_provisions_start_after_the_enacting_words_and_follow_their_numbers():
    instrument = _parse()
    assert instrument.instrument_type == "statutory_instrument"
    assert instrument.title["en"] == "Social Welfare (Income Limit) Regulations 2025 (S.I. No. 9 of 2025)"
    assert [u.citation.rsplit(", ", 1)[1] for u in instrument.units] == ["reg. 1", "reg. 2", "reg. 3", "Sch. 1"]
    three = instrument.units[2].versions[0].texts[0].content
    assert three.startswith("Income limit\n3. (1) The weekly income limit is €400.")
    assert "a numbered item that opens nothing" in three
    assert "Income limit" not in instrument.units[1].versions[0].texts[0].content


def test_a_table_keeps_its_rows_and_the_note_and_signature_are_left_out():
    instrument = _parse()
    schedule = instrument.units[-1].versions[0].texts[0].content
    assert "Up to €100.00 | 123.30" in schedule
    everything = "\n".join(u.versions[0].texts[0].content for u in instrument.units)
    assert "999" not in everything and "Official Seal" not in everything


def test_every_provision_starts_on_the_stated_commencement_date():
    instrument = _parse()
    assert instrument.adoption_date == date(2024, 12, 18)
    assert {u.versions[0].valid_from for u in instrument.units} == {date(2025, 1, 1)}
    assert instrument.units[0].versions[0].amendment_note["as_made"] is True


def test_the_id_resolves_and_fetches_the_print_page():
    (ref,) = IeResolver().resolve(CitationRef(jurisdiction="IE", citation="2017/si/56"), date(2025, 7, 1))
    assert ref.source_type == "statutory_instrument"
    assert url_for_ref(ref) == "https://www.irishstatutebook.ie/eli/2017/si/56/made/en/print"
    assert IE_URL_SOURCE.id_pattern.findall("https://www.irishstatutebook.ie/eli/2017/si/56/made/en/html") == [
        "2017/si/56"
    ]


def _page(title: str, enacting: str, provisions: list[str]) -> bytes:
    body = "".join(P.format(style="", text=text) for text in [enacting, *provisions])
    return (
        f"<html><head><title>S.I. No. 534/2024 - {title}</title></head><body>"
        f'<div class="act-content" id="act"><table>{body}<!--End Content--></table></div></body></html>'
    ).encode()


def _parse_page(page: bytes, source_id: str = "2024/si/534"):
    ref = SourceRef(jurisdiction="IE", source_code="IE-EISB", source_id=source_id, source_type="statutory_instrument")
    snapshot = Snapshot(id=uuid.uuid4(), source_code="IE-EISB", url="https://x", content_hash="x", raw_content=page)
    return parse_si(page, ref, snapshot)


PRSI = _page(
    "Social Welfare (Consolidated Contributions) (Amendment) Regulations 2024",
    "I, HEATHER HUMPHREYS, Minister for Social Protection, in exercise of the powers conferred on me by "
    "sections 4 (as amended by section 13 of the Social Welfare and Pensions Act 2010 (No. 37 of 2010)) and 13 "
    "of the Social Welfare Consolidation Act 2005 (No. 26 of 2005), and section 5(1) of the Social Welfare "
    "(Miscellaneous Provisions) Act 2008 (No. 22 of 2008), hereby make the following regulations:",
    [
        "1. These Regulations come into operation on the 1st day of October 2024.",
        "2. Article 90 of the Principal Regulations is amended.",
        "3. Regulation 2 applies to contributions paid after this regulation comes into operation.",
    ],
)


def test_the_enabling_words_give_the_maker_its_level_and_the_parent_act_sections():
    doc = _parse_page(PRSI)
    (instrument,) = doc.instruments
    assert instrument.metadata["made_by"] == "Minister for Social Protection"
    assert instrument.metadata["norm_level"] == "ministerial_order"
    assert instrument.metadata["enabling"] == [
        {"act": "Social Welfare Consolidation Act 2005", "national_id": "2005/act/26", "provisions": ["4", "13"]},
        {
            "act": "Social Welfare (Miscellaneous Provisions) Act 2008",
            "national_id": "2008/act/22",
            "provisions": ["5"],
        },
    ]
    # «(as amended by … Act 2010 …)» names an amender, not a parent
    assert [(r.relation_type, r.to_ref, r.to_unit) for r in doc.relations] == [
        ("implements", "2005/act/26", "2005/act/26/section/4"),
        ("implements", "2005/act/26", "2005/act/26/section/13"),
        ("implements", "2008/act/22", "2008/act/22/section/5"),
    ]
    assert {r.effective_date for r in doc.relations} == {date(2024, 10, 1)}
    assert {r.from_ref for r in doc.relations} == {"2024/si/534"}


def test_a_regulation_amending_another_instruments_articles_keeps_its_own_term():
    (instrument,) = _parse_page(PRSI).instruments
    assert instrument.metadata["provision_term"] == "regulation"
    assert instrument.units[1].citation.endswith(", reg. 2")
    assert instrument.units[1].unit_type == "regulation"


def test_provisions_called_articles_are_cited_as_articles_under_the_same_identity():
    page = _page(
        "Social Welfare (Consolidated Contributions and Insurability) Regulations 1996",
        "The Minister for Social Welfare, in exercise of the powers conferred on him by section 3 of the "
        "Social Welfare (Consolidation) Act 1993 (No. 27 of 1993), hereby makes the following Regulations:",
        [
            "1. These Regulations may be cited as the Social Welfare (Consolidated Contributions) Regulations 1996.",
            "2. (1) Subject to article 3, a contribution is payable.",
            "3. In this article, “week” means a contribution week.",
        ],
    )
    (instrument,) = _parse_page(page, "1996/si/312").instruments
    assert instrument.metadata["provision_term"] == "article"
    assert [u.citation.rsplit(", ", 1)[1] for u in instrument.units] == ["art. 1", "art. 2", "art. 3"]
    assert [u.national_id for u in instrument.units][1] == "1996/si/312/reg_2"  # identity unchanged
    assert instrument.metadata["made_by"] == "The Minister for Social Welfare"


def test_a_government_order_is_a_government_regulation():
    page = _page(
        "Finance Act 2024 (Commencement) Order 2024",
        "The Government, in exercise of the powers conferred on them by section 5 of the Finance Act 2024 "
        "(No. 1 of 2024), hereby order as follows:",
        ["1. This Order may be cited as the Finance Act 2024 (Commencement) Order 2024."],
    )
    doc = _parse_page(page)
    assert doc.instruments[0].metadata["norm_level"] == "government_regulation"
    assert doc.instruments[0].metadata["provision_term"] == "article"
    assert [r.to_unit for r in doc.relations] == ["2024/act/1/section/5"]


def test_an_si_naming_no_numbered_act_records_no_parent():
    doc = _parse_page(PAGE, "2025/si/9")
    assert doc.relations == []
    assert doc.instruments[0].metadata["enabling"] == []
    assert doc.instruments[0].metadata["made_by"] == "I, A MINISTER"


def test_an_act_named_by_its_title_alone_is_kept_by_title_with_its_sections():
    page = _page(
        "Social Welfare (Increase for Qualified Adult) (No. 2) Regulations 2020",
        "I, REGINA DOHERTY, Minister for Employment Affairs and Social Protection, in the exercise of the powers "
        "conferred on me by sections 4 (amended by section 96 of the Ministers and Secretaries (Amendment) Act 2011 "
        "(No. 10 of 2011)), 40A (inserted by section 6 of the Health (Preservation and Protection and other "
        "Emergency Measures in the Public Interest) Act 2020 (No. 1 of 2020)) and 292 (all amended by section 8 of "
        "the Social Welfare Act 2017) of the Social Welfare Consolidation Act 2005 , with the consent of the "
        "Minister for Public Expenditure and Reform, hereby make the following Regulations:",
        ["1. These Regulations come into operation on 1 May 2020."],
    )
    doc = _parse_page(page, "2020/si/221")
    assert doc.instruments[0].metadata["made_by"] == "Minister for Employment Affairs and Social Protection"
    assert [(r.to_ref, r.to_title, r.to_unit, r.to_provision) for r in doc.relations] == [
        (None, "Social Welfare Consolidation Act 2005", None, "section/4"),
        (None, "Social Welfare Consolidation Act 2005", None, "section/40A"),
        (None, "Social Welfare Consolidation Act 2005", None, "section/292"),
    ]


def test_powers_conferred_under_a_section_count_too():
    page = _page(
        "Universal Social Charge Regulations 2018",
        "The Revenue Commissioners, in exercise of the powers conferred on them under section 531AAB of the "
        "Taxes Consolidation Act 1997 (No. 39 of 1997), hereby make the following Regulations:",
        ["1. These Regulations may be cited as the Universal Social Charge Regulations 2018."],
    )
    doc = _parse_page(page, "2018/si/510")
    assert [r.to_unit for r in doc.relations] == ["1997/act/39/section/531AAB"]
    assert doc.instruments[0].metadata["norm_level"] == "ministerial_order"


def test_inserted_text_and_a_place_in_the_act_do_not_mislead():
    page = _page(
        "Social Welfare (Consolidated Contributions and Insurability) (Amendment) Regulations 2024",
        "I, HEATHER HUMPHREYS, Minister for Social Protection, in exercise of the powers conferred on me by "
        "section 4 of, and Part I of the First Schedule to, the Social Welfare (Consolidation) Act, 1993 "
        "(No. 27 of 1993), hereby make the following Regulations:",
        [
            "1. These Regulations may be cited as the Social Welfare (Amendment) Regulations 2024.",
            "2. Article 89 of the Principal Regulations is amended by substituting: “89A. (1) In this article, "
            "‘week’ means a contribution week. (2) Subject to article 91, this article applies.”",
        ],
    )
    (instrument,) = _parse_page(page).instruments
    assert instrument.metadata["provision_term"] == "regulation"
    assert instrument.metadata["enabling"] == [
        {"act": "Social Welfare (Consolidation) Act, 1993", "national_id": "1993/act/27", "provisions": ["4"]}
    ]


def test_a_section_letter_printed_apart_stays_with_its_number():
    page = _page(
        "Student Grant Scheme Regulations 2023",
        "I, SIMON HARRIS, Minister for Further and Higher Education, Research, Innovation and Science, in exercise of "
        "the powers conferred on me by sections 4 , 14 and 14 A of the Student Support Act 2011 (No. 4 of 2011), "
        "hereby make the following regulations:",
        ["1. These Regulations may be cited as the Student Grant Scheme Regulations 2023."],
    )
    assert [r.to_unit for r in _parse_page(page, "2023/si/93").relations] == [
        "2011/act/4/section/4",
        "2011/act/4/section/14",
        "2011/act/4/section/14A",
    ]
