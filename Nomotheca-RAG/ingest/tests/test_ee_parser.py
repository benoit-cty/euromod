"""Parser and adapter tests for the Estonian Riigi Teataja payloads (inline fixtures).

Fixtures are trimmed excerpts of real payloads fetched on 2026-11-27 from
www.riigiteataja.ee (XML: /public-api/api/v1/akt/<id>/xml, version lists:
/api/oigusakt_otsing/1/otsi).
"""

import json
from datetime import date
from uuid import uuid4

import pytest
from nomotheca_ingest.core.ir import CitationRef, Snapshot, SourceRef, VersionStatus
from nomotheca_ingest.countries.ee.adapter import EE_URL_SOURCE, EeAdapter
from nomotheca_ingest.countries.ee.parser import KNOWN_ACTS, POLICY_DATES, parse_rt, select_versions
from nomotheca_ingest.countries.ee.resolver import EeResolver


def _ref(source_id: str, source_type: str = "consolidation", **metadata) -> SourceRef:
    return SourceRef(
        jurisdiction="EE", source_code="EE-RT", source_id=source_id, source_type=source_type, metadata=metadata
    )


def _snapshot(status: int = 200) -> Snapshot:
    return Snapshot(
        id=uuid4(),
        source_code="EE-RT",
        url="https://www.riigiteataja.ee/public-api/api/v1/akt/120122024005/xml",
        http_status=status,
        content_type="application/octet-stream;charset=UTF-8",
        content_hash="0" * 64,
        raw_content=b"",
    )


def _parse(payload: str | bytes, ref: SourceRef, status: int = 200):
    raw = payload.encode("utf-8") if isinstance(payload, str) else payload
    return parse_rt(raw, ref, _snapshot(status))


def _units(doc) -> dict:
    return {unit.path: unit for unit in doc.instruments[0].units}


# ---------------------------------------------------------------------------
# The income tax act (Tulumaksuseadus), group 161969
# ---------------------------------------------------------------------------

_TUMS_HEAD = """<?xml version="1.0" encoding="UTF-8"?>
<oigusakt id="15a356bc-5144-4d65-a8ca-27eff42dd8fb" xmlns="tyviseadus_1_10.02.2010"
  xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <metaandmed>
    <valjaandja>Riigikogu</valjaandja>
    <dokumentLiik>seadus</dokumentLiik>
    <tekstiliik>terviktekst</tekstiliik>
    <lyhend>TuMS</lyhend><dokumentEtapp>avaldamine</dokumentEtapp>
    <vastuvoetud>
      <aktikuupaev>1999-12-15</aktikuupaev>
      <avaldamismarge><RTosa>RT I</RTosa><RTaasta>1999</RTaasta><RTnr>101</RTnr><RTartikkel>903</RTartikkel>
        <aktViide>78069</aktViide></avaldamismarge>
      <joustumine>2000-01-01</joustumine>
    </vastuvoetud>
    <kehtivus>
      <kehtivuseAlgus>{start}</kehtivuseAlgus>
      <kehtivuseLopp>{end}+02:00</kehtivuseLopp>
    </kehtivus>
    <globaalID>{globaal_id}</globaalID>
    <terviktekstiGrupiID>161969</terviktekstiGrupiID>
  </metaandmed>
  <aktinimi><nimi><pealkiri>Tulumaksuseadus</pealkiri>
    <normtehnmarkus><normtehnmarkusNr>1</normtehnmarkusNr></normtehnmarkus></nimi></aktinimi>
  <muutmismarge>
    <aktikuupaev>2000-06-14</aktikuupaev>
    <avaldamismarge><RTosa>RT I</RTosa><RTaasta>2000</RTaasta><RTnr>58</RTnr><RTartikkel>377</RTartikkel>
      <aktViide>72164</aktViide></avaldamismarge>
    <joustumine>2000-01-01</joustumine>
  </muutmismarge>
  <sisu>
    <peatykk id="ptk1">
      <peatykkNr>1</peatykkNr>
      <kuvatavNr><![CDATA[1. peatükk]]></kuvatavNr>
      <peatykkPealkiri>ÜLDSÄTTED</peatykkPealkiri>
      <paragrahv id="para4">
        <paragrahvNr>4</paragrahvNr>
        <kuvatavNr><![CDATA[§ 4. ]]></kuvatavNr>
        <paragrahvPealkiri>Maksumäärad</paragrahvPealkiri>
{subsection_1}
        <loige id="para4lg2">
          <loigeNr>2</loigeNr>
          <kuvatavNr><![CDATA[(2)]]></kuvatavNr>
          <sisuTekst>
            <tavatekst>Paragrahvi 20<sup>1</sup> lõikes 4 ning § 21 lõigetes 2, 3 ja 3<sup>2</sup> nimetatud tulu
              puhul on tulumaksu määr 10%.</tavatekst>
          </sisuTekst>
          <muutmismarge>
            <avaldamismarge><RTosa>RT I</RTosa><avaldamineKuupaev>2023-03-17</avaldamineKuupaev>
              <RTartikkel>5</RTartikkel><aktViide>117032023005</aktViide></avaldamismarge>
            <joustumine>2023-03-27</joustumine>
          </muutmismarge>
        </loige>
        <loige id="para4lg3">
          <loigeNr>3</loigeNr>
          <kuvatavNr><![CDATA[(3)]]></kuvatavNr>
          <muutmismarge>
            <tavatekst>Kehtetu - </tavatekst>
            <avaldamismarge><RTosa>RT I</RTosa><RTaasta>2003</RTaasta><RTnr>88</RTnr><RTartikkel>587</RTartikkel>
              <aktViide>690814</aktViide></avaldamismarge>
            <joustumine>2005-01-01</joustumine>
          </muutmismarge>
        </loige>
      </paragrahv>
    </peatykk>
    <peatykk id="ptk4">
      <peatykkNr>4</peatykkNr>
      <kuvatavNr><![CDATA[4. peatükk]]></kuvatavNr>
      <peatykkPealkiri>RESIDENDIST FÜÜSILISE ISIKU TULUST TEHTAVAD MAHAARVAMISED</peatykkPealkiri>
      <paragrahv id="para23b1">
        <paragrahvNr ylaIndeks="1">23</paragrahvNr>
        <kuvatavNr><![CDATA[§ 23<sup>1</sup>. ]]></kuvatavNr>
        <paragrahvPealkiri>Täiendav maksuvaba tulu lapse ülalpidamise korral</paragrahvPealkiri>
        <muutmismarge>
          <tavatekst>Kehtetu - </tavatekst>
          <avaldamismarge><RTosa>RT I</RTosa><avaldamineKuupaev>2023-06-30</avaldamineKuupaev>
            <RTartikkel>107</RTartikkel><aktViide>130062023107</aktViide></avaldamismarge>
          <joustumine>2024-01-01</joustumine>
        </muutmismarge>
      </paragrahv>
      <paragrahv id="para28b1">
        <paragrahvNr ylaIndeks="1">28</paragrahvNr>
        <kuvatavNr><![CDATA[§ 28<sup>1</sup>. ]]></kuvatavNr>
        <paragrahvPealkiri>Kolmanda riigi kodaniku mahaarvamised</paragrahvPealkiri>
        <sisuTekst>
          <tavatekst>Mahaarvamisi võib teha üksnes Eestis maksustatavast tulust.</tavatekst>
        </sisuTekst>
      </paragrahv>
    </peatykk>
  </sisu>
</oigusakt>
"""

# § 4 lõige 1 as it read until 31 December 2024, and from 1 January 2025.
_RATE_20 = """        <loige id="para4lg1">
          <loigeNr>1</loigeNr>
          <kuvatavNr><![CDATA[(1)]]></kuvatavNr>
          <sisuTekst>
            <tavatekst>Tulumaksu määr, välja arvatud lõigetes 2, 4 ja 5 ning § 43 lõikes 4 nimetatud juhtudel,
              on 20%.</tavatekst>
          </sisuTekst>
          <muutmismarge>
            <avaldamismarge><RTosa>RT I</RTosa><avaldamineKuupaev>2017-07-07</avaldamineKuupaev>
              <RTartikkel>3</RTartikkel><aktViide>107072017003</aktViide></avaldamismarge>
            <joustumine>2018-01-01</joustumine>
          </muutmismarge>
        </loige>"""
_RATE_22 = """        <loige id="para4lg1">
          <loigeNr>1</loigeNr>
          <kuvatavNr><![CDATA[(1)]]></kuvatavNr>
          <sisuTekst>
            <tavatekst>Tulumaksu määr, välja arvatud lõigetes 2 ja 5 ning § 43 lõikes 4 nimetatud juhtudel,
              on 22%.</tavatekst>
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
          <sisuTekst>
            <tavatekst>Paragrahvi 1 lõigetes 2, 3, 4 ja 6‒8 nimetatud maksuobjekti puhul jagatakse maksustatav
              summa enne maksumääraga korrutamist arvuga 0,78.</tavatekst>
          </sisuTekst>
          <muutmismarge>
            <avaldamismarge><RTosa>RT I</RTosa><avaldamineKuupaev>2023-06-30</avaldamineKuupaev>
              <RTartikkel>107</RTartikkel><aktViide>130062023107</aktViide></avaldamismarge>
            <joustumine>2025-01-01</joustumine>
            <tavatekst>, rakendatakse tagasiulatuvalt 2024. aasta 1. jaanuarist.</tavatekst>
          </muutmismarge>
        </loige>"""

# Three of the sampled versions: 1 July 2023, 1 July 2024 and 1 January 2025.
TUMS_2023_07 = _TUMS_HEAD.format(start="2023-07-01", end="2023-11-30", globaal_id="130062023081", subsection_1=_RATE_20)
TUMS_2024_07 = _TUMS_HEAD.format(start="2024-07-01", end="2024-12-12", globaal_id="102052024015", subsection_1=_RATE_20)
TUMS_2025_01 = _TUMS_HEAD.format(start="2025-01-01", end="2025-08-31", globaal_id="120122024005", subsection_1=_RATE_22)


def test_version_parses_instrument_metadata():
    doc = _parse(TUMS_2025_01, _ref("tt-161969/120122024005"))
    instrument = doc.instruments[0]
    assert instrument.jurisdiction == "EE"
    assert instrument.source_code == "EE-RT"
    # The group of consolidated texts, prefixed: /akt/161969 is another act.
    assert instrument.national_id == "tt-161969"
    assert instrument.instrument_type == "seadus"
    assert instrument.title == {"et": "Tulumaksuseadus"}
    assert instrument.adoption_date == date(1999, 12, 15)
    assert instrument.eli is None
    assert instrument.metadata["globaal_id"] == "120122024005"
    assert instrument.metadata["grupi_id"] == "161969"
    assert instrument.metadata["lyhend"] == "TuMS"
    assert instrument.metadata["avaldatud"] == "RT I 1999, 101, 903"
    assert instrument.metadata["url"] == "https://www.riigiteataja.ee/akt/120122024005"
    assert doc.metadata["valid_from"] == "2025-01-01"
    assert doc.metadata["valid_to"] == "2025-08-31"


def test_one_unit_per_paragraph_with_estonian_citations_and_ltree_safe_paths():
    units = _units(_parse(TUMS_2025_01, _ref("tt-161969/120122024005")))
    assert list(units) == ["para4", "para23b1", "para28b1"]
    rates = units["para4"]
    assert rates.unit_type == "paragrahv"
    assert rates.citation == "TuMS § 4"
    assert rates.national_id == "tt-161969/para4"
    assert rates.metadata == {"peatykk": "1. peatükk ÜLDSÄTTED", "pealkiri": "Maksumäärad"}
    # § 23¹ is its own paragraph, not § 231.
    assert units["para23b1"].citation == "TuMS § 23¹"
    for unit in units.values():
        assert unit.path.replace("_", "").isalnum()


def test_a_paragraph_starts_when_its_last_amendment_took_effect():
    units = _units(_parse(TUMS_2025_01, _ref("tt-161969/120122024005")))
    version = units["para4"].versions[0]
    # Not the version's own start, the paragraph's: here they coincide, below they do not.
    assert version.valid_from == date(2025, 1, 1)
    # Open-ended: the loader closes a version when the paragraph's next one arrives.
    assert version.valid_to is None
    assert version.status is VersionStatus.IN_FORCE
    assert version.source_version_id == "tt-161969/para4@2025-01-01"
    assert version.amendment_note == {"start_basis": "amendment", "avaldamismarge": "RT I, 30.06.2023, 107"}
    assert version.metadata == {"globaal_id": "120122024005"}


def test_an_unchanged_paragraph_is_the_same_version_in_every_sampled_text():
    # Riigi Teataja republishes the whole act for each period. § 4 read the
    # same on 1 July 2023 and 1 July 2024: one version, started 27 March 2023,
    # whichever sampled text it is read from. The loader then holds one row.
    earlier = _units(_parse(TUMS_2023_07, _ref("tt-161969/130062023081")))["para4"].versions[0]
    later = _units(_parse(TUMS_2024_07, _ref("tt-161969/102052024015")))["para4"].versions[0]
    assert earlier.valid_from == later.valid_from == date(2023, 3, 27)
    assert earlier.source_version_id == later.source_version_id == "tt-161969/para4@2023-03-27"
    assert earlier.texts[0].content == later.texts[0].content
    assert "on 20%." in later.texts[0].content

    changed = _units(_parse(TUMS_2025_01, _ref("tt-161969/120122024005")))["para4"].versions[0]
    assert changed.source_version_id != later.source_version_id
    assert "on 22%." in changed.texts[0].content


def test_a_paragraph_never_amended_starts_with_the_act():
    units = _units(_parse(TUMS_2025_01, _ref("tt-161969/120122024005")))
    version = units["para28b1"].versions[0]
    assert version.valid_from == date(2000, 1, 1)
    assert version.amendment_note == {"start_basis": "act_entry_into_force"}
    assert version.source_version_id == "tt-161969/para28b1@2000-01-01"


def test_paragraph_text_keeps_numbers_superscripts_and_amendment_notes():
    units = _units(_parse(TUMS_2025_01, _ref("tt-161969/120122024005")))
    content = units["para4"].versions[0].texts[0].content
    lines = content.split("\n")
    assert lines[0] == "§ 4. Maksumäärad"
    # The subsection number stays on the line of its sentence, for a verbatim extract.
    assert lines[1] == (
        "(1) Tulumaksu määr, välja arvatud lõigetes 2 ja 5 ning § 43 lõikes 4 nimetatud juhtudel, on 22%."
    )
    # The amendment note, as the gazette prints it: publication and in-force date.
    assert lines[2] == "[RT I, 30.06.2023, 107 - jõust. 01.01.2025]"
    assert lines[3].startswith("(1¹) Paragrahvi 1 lõigetes 2, 3, 4 ja 6‒8")
    # In-text application notes are kept: here the change applies retroactively.
    assert lines[4] == (
        "[RT I, 30.06.2023, 107 - jõust. 01.01.2025, rakendatakse tagasiulatuvalt 2024. aasta 1. jaanuarist.]"
    )
    # «20<sup>1</sup>» is § 20 prim; flattened it would read § 201.
    assert "(2) Paragrahvi 20¹ lõikes 4 ning § 21 lõigetes 2, 3 ja 3² nimetatud tulu puhul" in content
    # A repealed subsection keeps its number and the pre-2010 gazette reference.
    assert lines[-1] == "(3) [Kehtetu - RT I 2003, 88, 587 - jõust. 01.01.2005]"
    # Publication bookkeeping never reaches the text.
    assert "130062023107" not in content
    assert "\t" not in content


def test_a_repealed_paragraph_is_a_stub_from_its_repeal_date():
    units = _units(_parse(TUMS_2025_01, _ref("tt-161969/120122024005")))
    version = units["para23b1"].versions[0]
    assert version.status is VersionStatus.REPEALED
    assert version.valid_from == date(2024, 1, 1)
    assert version.texts[0].content == (
        "§ 23¹. Täiendav maksuvaba tulu lapse ülalpidamise korral\n[Kehtetu - RT I, 30.06.2023, 107 - jõust. 01.01.2024]"
    )


# ---------------------------------------------------------------------------
# A text reached by its bare id only points at the act
# ---------------------------------------------------------------------------


def test_a_bare_id_points_at_the_version_list_and_loads_nothing():
    doc = _parse(TUMS_2025_01, _ref("120122024005", "instrument"))
    assert doc.instruments == []
    (child,) = doc.metadata["child_refs"]
    assert child["source_id"] == "tt-161969"
    assert child["source_type"] == "version_index"
    # What the documented search is keyed on travels with the reference.
    assert child["metadata"] == {
        "lyhend": "TuMS",
        "pealkiri": "Tulumaksuseadus",
        "dokument": "seadus",
        "valjaandja": "Riigikogu",
    }

    (item,) = EeAdapter().expand(doc)
    assert item.ref.source_id == "tt-161969"
    assert item.ref.source_code == "EE-RT"
    assert item.ref.metadata["lyhend"] == "TuMS"


# ---------------------------------------------------------------------------
# Version list: the documented search, filtered on the group
# ---------------------------------------------------------------------------


def _search_row(
    globaal_id, group, start, end, *, never=False, repeal=False, text="terviktekst", title="Tulumaksuseadus"
):
    return {
        "globaalID": globaal_id,
        "terviktekstID": group,
        "pealkiri": title,
        "lyhend": None if never else "TuMS",
        "kehtivus": {"algus": start, "lopp": end},
        "staatus": "avaldatud",
        "tekst": text,
        "liik": "seadus",
        "valjaandja": "Riigikogu",
        "mitteJoustunud": never,
        "kehtivKehtetus": repeal,
        "url": f"/akt/{globaal_id}.xml",
    }


# Twelve of the income tax act's 107 versions, out of order as the search
# answers them, and one of the planned versions that never took effect.
TUMS_ROWS = [
    _search_row(109072026066, 161969, "2026-10-01", "2026-11-30"),
    _search_row(122122021041, 161969, "2022-01-01", "2022-03-20"),
    _search_row(111072014023, 1027467, "2015-01-01", None, never=True),
    _search_row(110032022015, 161969, "2022-03-21", "2022-04-05"),
    _search_row(121112026045, 161969, "2027-01-01", None),
    _search_row(105042022005, 161969, "2022-04-06", "2022-06-26"),
    _search_row(120062022084, 161969, "2022-06-27", "2022-06-30"),
    _search_row(120062022085, 161969, "2022-07-01", "2022-12-22"),
    _search_row(103122024004, 161969, "2024-12-13", "2024-12-31"),
    _search_row(120122024005, 161969, "2025-01-01", "2025-08-31"),
    _search_row(109012025031, 161969, "2025-09-01", "2025-09-30"),
    _search_row(129042026004, 161969, "2026-05-09", "2026-09-30"),
    _search_row(121112026044, 161969, "2026-12-01", "2026-12-31"),
]


def _search_payload(rows, total=None, page=1, size=500) -> bytes:
    listing = {"kokku": len(rows) if total is None else total, "leht": page, "limiit": size}
    return json.dumps({"staatus": "OK", "paring": "/otsi", "metaandmed": listing, "aktid": rows}).encode()


def test_policy_dates_are_first_of_january_and_july():
    assert POLICY_DATES[0] == date(2022, 1, 1)
    assert POLICY_DATES[-1] == date(2026, 7, 1)
    assert len(POLICY_DATES) == 10


def test_version_list_keeps_the_versions_in_force_at_the_policy_dates_and_today():
    ref = _ref("tt-161969", "version_index", lyhend="TuMS", horizon="2026-11-27")
    doc = _parse(_search_payload(TUMS_ROWS), ref)
    assert doc.instruments == []
    ids = [child["source_id"] for child in doc.metadata["child_refs"]]
    # Oldest first. 1 January and 1 July 2025 fall in the same version; the
    # short-lived versions of spring 2022 and autumn 2025 are not sampled.
    assert ids == [
        "tt-161969/122122021041",
        "tt-161969/120062022085",
        "tt-161969/120122024005",
        "tt-161969/129042026004",
        "tt-161969/109072026066",
    ]
    assert all(child["source_type"] == "consolidation" for child in doc.metadata["child_refs"])
    assert doc.metadata["versions_available"] == 12
    assert doc.metadata["repealed_from"] is None


def test_version_list_never_takes_a_version_that_has_not_started():
    # The versions of 1 December 2026 and 1 January 2027 are already published.
    # A planned version can still be replaced before its day comes.
    ref = _ref("tt-161969", "version_index", lyhend="TuMS", horizon="2026-11-27")
    ids = [child["source_id"] for child in _parse(_search_payload(TUMS_ROWS), ref).metadata["child_refs"]]
    assert "tt-161969/121112026044" not in ids
    assert "tt-161969/121112026045" not in ids

    later = _ref("tt-161969", "version_index", lyhend="TuMS", horizon="2026-12-05")
    ids = [child["source_id"] for child in _parse(_search_payload(TUMS_ROWS), later).metadata["child_refs"]]
    assert ids[-1] == "tt-161969/121112026044"


def test_a_citation_resolved_at_a_date_also_takes_the_version_in_force_then():
    ref = _ref("tt-161969", "version_index", lyhend="TuMS", horizon="2026-11-27", as_of="2022-05-01")
    ids = [child["source_id"] for child in _parse(_search_payload(TUMS_ROWS), ref).metadata["child_refs"]]
    # 1 May 2022 falls in a version no policy date samples.
    assert "tt-161969/105042022005" in ids
    assert ids.index("tt-161969/105042022005") == 1


def test_version_list_drops_other_groups_and_planned_versions():
    # The date search returns one live row among dozens of planned versions
    # that never took effect, each filed under a group of its own.
    ref = _ref("tt-161969", "version_index", lyhend="TuMS", horizon="2026-11-27")
    ids = {child["source_id"] for child in _parse(_search_payload(TUMS_ROWS), ref).metadata["child_refs"]}
    assert not any("111072014023" in source_id for source_id in ids)

    orphan = _ref("tt-1027467", "version_index", pealkiri="Tulumaksuseadus", horizon="2026-11-27")
    doc = _parse(_search_payload(TUMS_ROWS), orphan)
    assert "child_refs" not in doc.metadata
    assert "never took effect" in doc.metadata["problem"]


def test_select_versions_is_bounded_by_the_horizon():
    rows = [
        {"id": "1", "start": "2021-07-01", "end": "2022-06-30", "repeal": False},
        {"id": "2", "start": "2022-07-01", "end": None, "repeal": False},
    ]
    assert [row["id"] for row in select_versions(rows, date(2022, 3, 1))] == ["1"]
    assert [row["id"] for row in select_versions(rows, date(2022, 9, 1))] == ["1", "2"]
    assert select_versions(rows, date(2020, 1, 1)) == []


# The Government's minimum wage regulations: a new regulation every year, the
# old one repealed. The fuzzy title search returns them all (and municipal
# regulations with similar titles); only the group asked for is kept.
_WAGE = "Töötasu alammäära kehtestamine"
WAGE_ROWS = [
    _search_row(109122023005, 1057908, "2024-01-01", "2024-12-31", text="algtekst-terviktekst", title=_WAGE),
    _search_row(121122024028, 1057908, "2025-01-01", None, repeal=True, title=_WAGE),
    _search_row(121122024026, 1060164, "2025-01-01", "2026-03-31", text="algtekst-terviktekst", title=_WAGE),
    _search_row(124032026007, 1060164, "2026-04-01", None, repeal=True, title=_WAGE),
    _search_row(124032026005, 1063142, "2026-04-01", None, text="algtekst-terviktekst", title=_WAGE),
]


def test_a_repealed_act_keeps_its_last_text_and_passes_the_repeal_date_on():
    ref = _ref("tt-1060164", "version_index", pealkiri=_WAGE, dokument="määrus", horizon="2026-11-27")
    doc = _parse(_search_payload(WAGE_ROWS), ref)
    (child,) = doc.metadata["child_refs"]
    # The repeal record (kehtivKehtetus) is not a text; it dates the end of the last one.
    assert child["source_id"] == "tt-1060164/121122024026"
    assert child["metadata"] == {"repealed_from": "2026-04-01"}
    assert doc.metadata["repealed_from"] == "2026-04-01"

    (item,) = EeAdapter().expand(doc)
    assert item.ref.metadata == {"repealed_from": "2026-04-01"}


def test_a_planned_repeal_does_not_close_the_act():
    ref = _ref("tt-1060164", "version_index", pealkiri=_WAGE, dokument="määrus", horizon="2026-03-01")
    (child,) = _parse(_search_payload(WAGE_ROWS), ref).metadata["child_refs"]
    assert child["metadata"] == {}


def test_a_long_search_is_followed_page_by_page_and_selected_on_the_last():
    ref = _ref("tt-161969", "version_index", pealkiri="Tulumaksuseadus", dokument="seadus", horizon="2026-11-27")
    first = _parse(_search_payload(TUMS_ROWS[:6], total=13, size=6), ref)
    (next_page,) = first.metadata["child_refs"]
    assert next_page["source_id"] == "tt-161969/leht-2"
    assert next_page["source_type"] == "version_index"
    # The search key, the day of the fetch and the rows found so far travel on.
    assert next_page["metadata"]["pealkiri"] == "Tulumaksuseadus"
    assert next_page["metadata"]["horizon"] == "2026-11-27"
    assert len(next_page["metadata"]["carry"]) == 5

    second_ref = _ref("tt-161969/leht-2", "version_index", **next_page["metadata"])
    second = _parse(_search_payload(TUMS_ROWS[6:12], total=13, page=2, size=6), second_ref)
    assert second.metadata["child_refs"][0]["source_id"] == "tt-161969/leht-3"

    third_ref = _ref("tt-161969/leht-3", "version_index", **second.metadata["child_refs"][0]["metadata"])
    last = _parse(_search_payload(TUMS_ROWS[12:], total=13, page=3, size=6), third_ref)
    assert [child["source_id"] for child in last.metadata["child_refs"]] == [
        "tt-161969/122122021041",
        "tt-161969/120062022085",
        "tt-161969/120122024005",
        "tt-161969/129042026004",
        "tt-161969/109072026066",
    ]


def test_a_search_that_lists_nothing_of_the_group_is_a_problem_not_an_empty_act():
    ref = _ref("tt-999", "version_index", pealkiri="Olematu seadus", horizon="2026-11-27")
    doc = _parse(_search_payload(TUMS_ROWS), ref)
    assert "lists no text of this group" in doc.metadata["problem"]
    with pytest.raises(RuntimeError, match="EE ingest stopped"):
        EeAdapter().expand(doc)


# ---------------------------------------------------------------------------
# Structures of the State Pension Insurance Act (RPKS), group 153716
# ---------------------------------------------------------------------------

RPKS_PAYLOAD = """<?xml version="1.0" encoding="UTF-8"?>
<oigusakt xmlns="tyviseadus_1_10.02.2010">
  <metaandmed>
    <valjaandja>Riigikogu</valjaandja>
    <dokumentLiik>seadus</dokumentLiik>
    <tekstiliik>terviktekst</tekstiliik>
    <lyhend>RPKS</lyhend>
    <vastuvoetud>
      <aktikuupaev>2001-12-05</aktikuupaev>
      <avaldamismarge><RTosa>RT I</RTosa><RTaasta>2001</RTaasta><RTnr>100</RTnr><RTartikkel>648</RTartikkel>
        <aktViide>72968</aktViide></avaldamismarge>
      <joustumine>2002-01-01</joustumine>
    </vastuvoetud>
    <kehtivus><kehtivuseAlgus>2026-10-01</kehtivuseAlgus><kehtivuseLopp>2026-12-31+02:00</kehtivuseLopp></kehtivus>
    <globaalID>111072026061</globaalID>
    <terviktekstiGrupiID>153716</terviktekstiGrupiID>
  </metaandmed>
  <aktinimi><nimi><pealkiri>Riikliku pensionikindlustuse seadus</pealkiri></nimi></aktinimi>
  <sisu>
    <peatykk id="ptk2">
      <peatykkNr>2</peatykkNr>
      <kuvatavNr><![CDATA[2. peatükk]]></kuvatavNr>
      <peatykkPealkiri>VANADUSPENSION</peatykkPealkiri>
      <paragrahv id="para7">
        <paragrahvNr>7</paragrahvNr>
        <kuvatavNr><![CDATA[§ 7. ]]></kuvatavNr>
        <paragrahvPealkiri>Õigus vanaduspensionile</paragrahvPealkiri>
        <loige id="para7lg1b1">
          <loigeNr ylaIndeks="1">1</loigeNr>
          <kuvatavNr><![CDATA[(1<sup>1</sup>)]]></kuvatavNr>
          <sisuTekst>
            <tavatekst>Vanaduspensioniea järkjärguliseks tõstmiseks tekib õigus vanaduspensionile
              1953.–1960. aastal sündinud isikutel alljärgnevalt sätestatud vanuses:</tavatekst>
            <HTMLKonteiner><![CDATA[<table>
  <tbody>
  <tr>
    <td>
      <center>Sünniaasta</center></td>
    <td width="60">
      <center>&#160;</center></td>
    <td>
      <center>Vanus</center></td></tr>
  <tr>
    <td>
      <p align="center">1953</p></td>
    <td>
      <p align="center">&#160;</p></td>
    <td>
      <p>63 a</p></td></tr>
  <tr>
    <td>
      <p align="center">1960</p></td>
    <td>
      <p align="center">&#160;</p></td>
    <td>
      <p>64 a 9 kuud</p></td></tr></tbody></table>]]></HTMLKonteiner>
          </sisuTekst>
          <muutmismarge>
            <avaldamismarge><RTosa>RT I</RTosa><RTaasta>2010</RTaasta><RTnr>18</RTnr><RTartikkel>97</RTartikkel>
              <aktViide>13302259</aktViide></avaldamismarge>
            <joustumine>2017-01-01</joustumine>
          </muutmismarge>
        </loige>
      </paragrahv>
      <paragrahv id="para7b1">
        <paragrahvNr ylaIndeks="1">7</paragrahvNr>
        <kuvatavNr><![CDATA[§ 7<sup>1</sup>. ]]></kuvatavNr>
        <paragrahvPealkiri>Vanaduspensioniea arvutamine</paragrahvPealkiri>
        <loige id="para7b1lg4">
          <loigeNr>4</loigeNr>
          <kuvatavNr><![CDATA[(4)]]></kuvatavNr>
          <sisuTekst>
            <tavatekst>Aastaks <i>t</i> vanaduspensioniea arvutamisel kasutatakse järgmist valemit:
            </tavatekst>
            <fail failKuvamine="tekstis" failNimi="RPKS_valem.png" failVorming="png" korgus="54"
              laius="755">iVBORw0KGgoAAAANSUhEUgAAAvMAAAA2CAMAAAB9YebLAAAAGXRFWHRTb2Z0d2FyZQBBZG9iZSBJ</fail>
          </sisuTekst>
          <muutmismarge>
            <avaldamismarge><RTosa>RT I</RTosa><avaldamineKuupaev>2019-01-03</avaldamineKuupaev>
              <RTartikkel>1</RTartikkel><aktViide>103012019001</aktViide></avaldamismarge>
            <joustumine>2021-01-01</joustumine>
          </muutmismarge>
        </loige>
      </paragrahv>
    </peatykk>
    <peatykk id="ptk3">
      <peatykkNr>3</peatykkNr>
      <kuvatavNr><![CDATA[3. peatükk]]></kuvatavNr>
      <peatykkPealkiri>TÖÖVÕIMETUSPENSION</peatykkPealkiri>
      <muutmismarge>
        <tavatekst>Kehtetu - </tavatekst>
        <avaldamismarge><RTosa>RT I</RTosa><avaldamineKuupaev>2014-12-13</avaldamineKuupaev>
          <RTartikkel>1</RTartikkel><aktViide>113122014001</aktViide></avaldamismarge>
        <joustumine>2017-01-01</joustumine>
        <tavatekst> (jõustumine muudetud - RT I, 17.12.2015, 1)</tavatekst>
      </muutmismarge>
      <paragrahv id="para14">
        <paragrahvNr kehtiv="0">14</paragrahvNr>
        <kuvatavNr>§ 14. </kuvatavNr>
        <sisuTekst>
          <tavatekst> – </tavatekst>
        </sisuTekst>
      </paragrahv>
      <paragrahv id="para19">
        <paragrahvNr kehtiv="0">19</paragrahvNr>
        <kuvatavNr>§ 19. </kuvatavNr>
        <muutmismarge>
          <tavatekst>Kehtetud - </tavatekst>
          <avaldamismarge><RTosa>RT I</RTosa><avaldamineKuupaev>2014-12-13</avaldamineKuupaev>
            <RTartikkel>1</RTartikkel><aktViide>113122014001</aktViide></avaldamismarge>
          <joustumine>2017-01-01</joustumine>
          <tavatekst> (jõustumine muudetud - RT I, 17.12.2015, 1)</tavatekst>
        </muutmismarge>
      </paragrahv>
    </peatykk>
    <peatykk id="ptk4">
      <peatykkNr>4</peatykkNr>
      <kuvatavNr><![CDATA[4. peatükk]]></kuvatavNr>
      <peatykkPealkiri>TOITJAKAOTUSPENSION</peatykkPealkiri>
      <muutmismarge>
        <tavatekst>Kehtetu - </tavatekst>
        <avaldamismarge><RTosa>RT I</RTosa><avaldamineKuupaev>2025-04-08</avaldamineKuupaev>
          <RTartikkel>1</RTartikkel><aktViide>108042025001</aktViide></avaldamismarge>
        <joustumine>2026-10-01</joustumine>
      </muutmismarge>
      <paragrahv id="para21">
        <paragrahvNr>21</paragrahvNr>
        <kuvatavNr><![CDATA[§ 21. ]]></kuvatavNr>
        <paragrahvPealkiri>Toitjakaotuspensioni suurus</paragrahvPealkiri>
        <loige id="para21lg1">
          <loigeNr>1</loigeNr>
          <kuvatavNr><![CDATA[(1)]]></kuvatavNr>
          <sisuTekst><tavatekst>Toitjakaotuspensioni arvutamise aluseks on toitja vanaduspension.</tavatekst>
          </sisuTekst>
        </loige>
      </paragrahv>
    </peatykk>
    <peatykk id="ptk14">
      <peatykkNr>14</peatykkNr>
      <kuvatavNr><![CDATA[14. peatükk]]></kuvatavNr>
      <peatykkPealkiri>RAKENDUSSÄTTED</peatykkPealkiri>
      <paragrahv id="para62">
        <paragrahvNr kehtiv="0">62</paragrahvNr>
        <kuvatavNr>§ 62. </kuvatavNr>
        <sisuTekst>
          <tavatekst> – </tavatekst>
        </sisuTekst>
      </paragrahv>
      <paragrahv id="para67">
        <paragrahvNr kehtiv="0">67</paragrahvNr>
        <kuvatavNr>§ 67. </kuvatavNr>
        <sisuTekst>
          <tavatekst>[Käesolevast tekstist välja jäetud.]</tavatekst>
        </sisuTekst>
      </paragrahv>
      <paragrahv id="para68">
        <paragrahvNr>68</paragrahvNr>
        <kuvatavNr><![CDATA[§ 68. ]]></kuvatavNr>
        <paragrahvPealkiri>Seaduse jõustumine</paragrahvPealkiri>
        <loige id="para68lg1">
          <loigeNr>1</loigeNr>
          <kuvatavNr><![CDATA[(1)]]></kuvatavNr>
          <sisuTekst>
            <tavatekst>Käesolev seadus jõustub 2002. aasta 1. jaanuaril.</tavatekst>
          </sisuTekst>
        </loige>
      </paragrahv>
    </peatykk>
  </sisu>
</oigusakt>
"""


def test_an_html_table_is_rendered_one_row_per_line():
    units = _units(_parse(RPKS_PAYLOAD, _ref("tt-153716/111072026061")))
    content = units["para7"].versions[0].texts[0].content
    # The pension-age table: each year beside its age, the spacer column gone.
    assert "| Sünniaasta | Vanus |" in content
    assert "| 1953 | 63 a |" in content
    assert "| 1960 | 64 a 9 kuud |" in content
    assert content.split("\n")[1].startswith("(1¹) Vanaduspensioniea järkjärguliseks tõstmiseks")
    assert "<td" not in content
    assert units["para7"].citation == "RPKS § 7"


def test_a_formula_published_as_a_picture_is_named_not_loaded():
    units = _units(_parse(RPKS_PAYLOAD, _ref("tt-153716/111072026061")))
    content = units["para7b1"].versions[0].texts[0].content
    assert "kasutatakse järgmist valemit: [pilt: RPKS_valem.png]" in content
    assert "iVBORw0KGgo" not in content
    assert units["para7b1"].citation == "RPKS § 7¹"


def test_a_folded_run_of_repealed_paragraphs_is_written_out():
    # «§ 14.–§ 19. [Kehtetud …]»: a paragraph held from an earlier version
    # would otherwise never learn that it was repealed.
    units = _units(_parse(RPKS_PAYLOAD, _ref("tt-153716/111072026061")))
    for number in range(14, 20):
        unit = units[f"para{number}"]
        version = unit.versions[0]
        assert unit.citation == f"RPKS § {number}"
        assert unit.national_id == f"tt-153716/para{number}"
        assert version.status is VersionStatus.REPEALED
        assert version.valid_from == date(2017, 1, 1)
        assert version.texts[0].content == (
            f"§ {number}. [Kehtetud - RT I, 13.12.2014, 1 - jõust. 01.01.2017 (jõustumine muudetud - RT I, 17.12.2015, 1)]"
        )


def test_a_chapter_repealed_as_a_whole_dates_and_marks_its_paragraphs():
    # § 21 carries no note of its own; the repeal is noted once, on chapter 4.
    units = _units(_parse(RPKS_PAYLOAD, _ref("tt-153716/111072026061")))
    version = units["para21"].versions[0]
    assert version.valid_from == date(2026, 10, 1)
    assert version.status is VersionStatus.REPEALED
    assert version.source_version_id == "tt-153716/para21@2026-10-01"
    assert version.texts[0].content.endswith("[Kehtetu - RT I, 08.04.2025, 1 - jõust. 01.10.2026]")
    assert units["para21"].metadata["peatykk"] == "4. peatükk TOITJAKAOTUSPENSION"


def test_provisions_left_out_of_the_consolidated_text_make_no_unit_in_an_old_act():
    # «§ 62.–§ 67. [Käesolevast tekstist välja jäetud.]»: amendments to other
    # acts, folded long before the first sampled version of a 2002 act.
    units = _units(_parse(RPKS_PAYLOAD, _ref("tt-153716/111072026061")))
    assert "para62" not in units
    assert "para67" not in units
    assert units["para68"].versions[0].valid_from == date(2002, 1, 1)


def test_provisions_left_out_of_a_young_act_replace_the_text_it_was_sampled_with():
    # The Labour Market Measures Act entered into force on 1 January 2024 and
    # its first versions printed § 36–50 in full. Once the gazette leaves them
    # out, each gets a stub on its own start (the same version identity), so
    # the loader replaces the spent amendment instead of keeping it in force.
    young = (
        RPKS_PAYLOAD.replace("<joustumine>2002-01-01</joustumine>", "<joustumine>2024-01-01</joustumine>")
        .replace("<aktikuupaev>2001-12-05</aktikuupaev>", "<aktikuupaev>2023-02-15</aktikuupaev>")
        .replace("<lyhend>RPKS</lyhend>", "<lyhend>TöMS</lyhend>")
    )
    units = _units(_parse(young, _ref("tt-1056097/130062026038")))
    for number in range(62, 68):
        version = units[f"para{number}"].versions[0]
        assert version.texts[0].content == f"§ {number}. [Käesolevast tekstist välja jäetud.]"
        assert version.valid_from == date(2024, 1, 1)
        assert version.source_version_id == f"tt-1056097/para{number}@2024-01-01"
        assert version.status is VersionStatus.IN_FORCE
    assert units["para62"].citation == "TöMS § 62"


# The same act as it stood on 1 January 2023: § 7¹ and § 68 lõige 2 were
# enacted in 2019 for 1 January 2024 and already printed. Then a run folded on
# superscript paragraphs, from the repealed labour market act (TTTS).
_ANNOUNCED_NOTE = """<muutmismarge>
            <avaldamismarge><RTosa>RT I</RTosa><avaldamineKuupaev>2019-01-03</avaldamineKuupaev>
              <RTartikkel>1</RTartikkel><aktViide>103012019001</aktViide></avaldamismarge>
            <joustumine>2024-01-01</joustumine>
          </muutmismarge>"""
ANNOUNCED_PAYLOAD = f"""<?xml version="1.0" encoding="UTF-8"?>
<oigusakt xmlns="tyviseadus_1_10.02.2010">
  <metaandmed>
    <valjaandja>Riigikogu</valjaandja><dokumentLiik>seadus</dokumentLiik><tekstiliik>terviktekst</tekstiliik>
    <vastuvoetud><aktikuupaev>2001-12-05</aktikuupaev><joustumine>2002-01-01</joustumine></vastuvoetud>
    <kehtivus><kehtivuseAlgus>2023-01-01</kehtivuseAlgus><kehtivuseLopp>2023-03-03+02:00</kehtivuseLopp></kehtivus>
    <globaalID>118022022008</globaalID>
    <terviktekstiGrupiID>153716</terviktekstiGrupiID>
  </metaandmed>
  <aktinimi><nimi><pealkiri>Riikliku pensionikindlustuse seadus</pealkiri></nimi></aktinimi>
  <sisu>
    <peatykk id="ptk2">
      <peatykkNr>2</peatykkNr><kuvatavNr><![CDATA[2. peatükk]]></kuvatavNr>
      <peatykkPealkiri>VANADUSPENSION</peatykkPealkiri>
      <paragrahv id="para7b1">
        <paragrahvNr ylaIndeks="1">7</paragrahvNr>
        <kuvatavNr><![CDATA[§ 7<sup>1</sup>. ]]></kuvatavNr>
        <paragrahvPealkiri>Vanaduspensioniiga aastatel 2027–2029</paragrahvPealkiri>
        <loige id="para7b1lg1">
          <loigeNr>1</loigeNr><kuvatavNr><![CDATA[(1)]]></kuvatavNr>
          <sisuTekst><tavatekst>Alates 2027. aastast on vanaduspensioniiga 65 aastat, millele on lisatud
            65-aastaste isikute eeldatava eluea muutus.</tavatekst></sisuTekst>
        </loige>
        <loige id="para7b1lg9">
          <loigeNr>9</loigeNr><kuvatavNr><![CDATA[(9)]]></kuvatavNr>
          <sisuTekst><tavatekst>Isikule käesoleva seaduse § 9<sup>1</sup> alusel vanaduspensioni määramisel
            lähtutakse käesoleva paragrahvi lõike 6 alusel kehtestatud vanaduspensionieast.</tavatekst></sisuTekst>
          {_ANNOUNCED_NOTE}
        </loige>
      </paragrahv>
      <paragrahv id="para11">
        <paragrahvNr>11</paragrahvNr><kuvatavNr><![CDATA[§ 11. ]]></kuvatavNr>
        <paragrahvPealkiri>Vanaduspensioni suurus</paragrahvPealkiri>
        <loige id="para11lg2">
          <loigeNr>2</loigeNr><kuvatavNr><![CDATA[(2)]]></kuvatavNr>
          <sisuTekst><tavatekst>Pensioni aastahinne on ühe pensioniõigusliku staaži aasta, kindlustusosaku ja
            solidaarosaku 1,000 rahaline väärtus.</tavatekst></sisuTekst>
          <muutmismarge>
            <avaldamismarge><RTosa>RT I</RTosa><avaldamineKuupaev>2019-01-03</avaldamineKuupaev>
              <RTartikkel>1</RTartikkel><aktViide>103012019001</aktViide></avaldamismarge>
            <joustumine>2021-01-01</joustumine>
          </muutmismarge>
        </loige>
        <loige id="para11lg6">
          <loigeNr>6</loigeNr><kuvatavNr><![CDATA[(6)]]></kuvatavNr>
          <sisuTekst><tavatekst>Vanaduspensioniea saabumisel arvutatakse pension ümber.</tavatekst></sisuTekst>
          {_ANNOUNCED_NOTE}
        </loige>
      </paragrahv>
      <paragrahv id="para37b1">
        <paragrahvNr kehtiv="0" ylaIndeks="1">37</paragrahvNr>
        <kuvatavNr><![CDATA[§ 37<sup>1</sup>. ]]></kuvatavNr>
        <sisuTekst><tavatekst> – </tavatekst></sisuTekst>
      </paragrahv>
      <paragrahv id="para37b7">
        <paragrahvNr kehtiv="0" ylaIndeks="7">37</paragrahvNr>
        <kuvatavNr><![CDATA[§ 37<sup>7</sup>. ]]></kuvatavNr>
        <muutmismarge>
          <tavatekst>Kehtetud - </tavatekst>
          <avaldamismarge><RTosa>RT I</RTosa><avaldamineKuupaev>2016-12-24</avaldamineKuupaev>
            <RTartikkel>1</RTartikkel><aktViide>124122016001</aktViide></avaldamismarge>
          <joustumine>2017-01-01</joustumine>
        </muutmismarge>
      </paragrahv>
    </peatykk>
  </sisu>
</oigusakt>
"""


def test_a_paragraph_printed_ahead_of_its_day_waits_for_a_version_in_which_it_is_in_force():
    # § 7¹ took effect on 1 January 2024; the text of 1 January 2023 already
    # prints it. Loaded from that text it would stand as law a year early.
    units = _units(_parse(ANNOUNCED_PAYLOAD, _ref("tt-153716/118022022008")))
    assert "para7b1" not in units


def test_an_announced_subsection_is_left_out_until_its_day():
    units = _units(_parse(ANNOUNCED_PAYLOAD, _ref("tt-153716/118022022008")))
    version = units["para11"].versions[0]
    content = version.texts[0].content
    assert "(2) Pensioni aastahinne on" in content
    assert "(6) Vanaduspensioniea saabumisel" not in content
    assert "01.01.2024" not in content
    # The paragraph's own start is untouched by a note that has not taken effect.
    assert version.valid_from == date(2021, 1, 1)


def test_a_run_folded_on_superscript_paragraphs_is_written_out():
    # «§ 37¹.–§ 37⁷. [Kehtetud …]»: "⁷".isdigit() is true and int("⁷") is not.
    units = _units(_parse(ANNOUNCED_PAYLOAD, _ref("tt-153716/118022022008")))
    run = [f"para37b{index}" for index in range(1, 8)]
    assert [path for path in units if path.startswith("para37")] == run
    assert units["para37b4"].citation == "RPKS § 37⁴"
    assert units["para37b4"].versions[0].texts[0].content == (
        "§ 37⁴. [Kehtetud - RT I, 24.12.2016, 1 - jõust. 01.01.2017]"
    )


def test_citations_are_unique_within_an_act():
    units = _units(_parse(RPKS_PAYLOAD, _ref("tt-153716/111072026061")))
    citations = [unit.citation for unit in units.values()]
    assert len(citations) == len(set(citations))


# ---------------------------------------------------------------------------
# Changes that no note on the paragraph dates
# ---------------------------------------------------------------------------

# The Health Insurance Act on 1 July 2023. On 1 April 2023 «haigekassa» became
# «Tervisekassa» throughout the act: noted once, on the act. § 4 changed with
# its own notes untouched; § 1 does not name the fund.
RAKS_PAYLOAD = """<?xml version="1.0" encoding="UTF-8"?>
<oigusakt xmlns="tyviseadus_1_10.02.2010">
  <metaandmed>
    <valjaandja>Riigikogu</valjaandja><dokumentLiik>seadus</dokumentLiik><tekstiliik>terviktekst</tekstiliik>
    <lyhend>RaKS</lyhend>
    <vastuvoetud><aktikuupaev>2002-06-19</aktikuupaev></vastuvoetud>
    <kehtivus><kehtivuseAlgus>2023-07-01</kehtivuseAlgus><kehtivuseLopp>2023-12-24+02:00</kehtivuseLopp></kehtivus>
    <globaalID>111032023082</globaalID>
    <terviktekstiGrupiID>162949</terviktekstiGrupiID>
  </metaandmed>
  <aktinimi><nimi><pealkiri>Ravikindlustuse seadus</pealkiri></nimi></aktinimi>
  <muutmismarge>
    <aktikuupaev>2014-06-19</aktikuupaev>
    <avaldamismarge><RTosa>RT I</RTosa><avaldamineKuupaev>2014-06-29</avaldamineKuupaev>
      <RTartikkel>109</RTartikkel><aktViide>129062014109</aktViide></avaldamismarge>
    <joustumine>2014-07-01</joustumine>
    <tavatekst>, Vabariigi Valitsuse seaduse § 107³ lõike 4 alusel asendatud ministrite ametinimetused.</tavatekst>
  </muutmismarge>
  <muutmismarge>
    <aktikuupaev>2023-02-22</aktikuupaev>
    <avaldamismarge><RTosa>RT I</RTosa><avaldamineKuupaev>2023-03-11</avaldamineKuupaev>
      <RTartikkel>9</RTartikkel><aktViide>111032023009</aktViide></avaldamismarge>
    <joustumine>2023-04-01</joustumine>
    <tavatekst>, seaduses asendatud sõna „haigekassa” sõnaga „Tervisekassa” vastavas käändes</tavatekst>
  </muutmismarge>
  <sisu>
    <peatykk id="ptk1">
      <peatykkNr>1</peatykkNr><kuvatavNr><![CDATA[1. peatükk]]></kuvatavNr>
      <peatykkPealkiri>ÜLDSÄTTED</peatykkPealkiri>
      <paragrahv id="para1">
        <paragrahvNr>1</paragrahvNr><kuvatavNr><![CDATA[§ 1. ]]></kuvatavNr>
        <paragrahvPealkiri>Seaduse reguleerimisala</paragrahvPealkiri>
        <loige id="para1lg1">
          <loigeNr>1</loigeNr><kuvatavNr><![CDATA[(1)]]></kuvatavNr>
          <sisuTekst><tavatekst>Käesolev seadus reguleerib solidaarset ravikindlustust (edaspidi
            ravikindlustus).</tavatekst></sisuTekst>
          <veaparandus>
            <veaparandusKuupaev>2022-02-16</veaparandusKuupaev>
            <veaparandusKellaaeg>14:00:00</veaparandusKellaaeg>
            <veaparandusTekst>Veaparandus. Parandatud ilmne ebatäpsus Riigi Teataja seaduse § 10 lõike 4
              alusel.</veaparandusTekst>
          </veaparandus>
        </loige>
      </paragrahv>
      <paragrahv id="para4">
        <paragrahvNr>4</paragrahvNr><kuvatavNr><![CDATA[§ 4. ]]></kuvatavNr>
        <paragrahvPealkiri>Tervishoiuteenuste arendamine ja tervise edendamine</paragrahvPealkiri>
        <muutmismarge>
          <avaldamismarge><RTosa>RT I</RTosa><avaldamineKuupaev>2017-12-28</avaldamineKuupaev>
            <RTartikkel>4</RTartikkel><aktViide>128122017004</aktViide></avaldamismarge>
          <joustumine>2018-01-01</joustumine>
        </muutmismarge>
        <loige id="para4lg2">
          <loigeNr>2</loigeNr><kuvatavNr><![CDATA[(2)]]></kuvatavNr>
          <sisuTekst><tavatekst>Tervisekassa osaleb tervise edendamise sihtotstarbeliste projektide rahastamises
            Tervisekassa eelarves selleks ette nähtud summade ulatuses.</tavatekst></sisuTekst>
        </loige>
      </paragrahv>
    </peatykk>
  </sisu>
</oigusakt>
"""


def test_a_word_replaced_throughout_the_act_dates_the_paragraphs_that_hold_it():
    units = _units(_parse(RAKS_PAYLOAD, _ref("tt-162949/111032023082")))
    renamed = units["para4"].versions[0]
    # Not 1 January 2018, the paragraph's own note: its text is of 1 April 2023.
    # On the older date the loader would write «Tervisekassa» over the version
    # that read «haigekassa» until 31 March 2023.
    assert renamed.valid_from == date(2023, 4, 1)
    assert renamed.source_version_id == "tt-162949/para4@2023-04-01"
    assert renamed.amendment_note == {"start_basis": "amendment", "avaldamismarge": "RT I, 11.03.2023, 9"}
    # A paragraph that does not hold the word keeps its own date. This act
    # states no entry into force, so the day it was adopted stands in.
    untouched = units["para1"].versions[0]
    assert untouched.valid_from == date(2002, 6, 19)
    assert untouched.amendment_note == {"start_basis": "act_adoption"}


def test_an_erratum_note_is_left_out_of_the_text():
    units = _units(_parse(RAKS_PAYLOAD, _ref("tt-162949/111032023082")))
    content = units["para1"].versions[0].texts[0].content
    assert content == (
        "§ 1. Seaduse reguleerimisala\n"
        "(1) Käesolev seadus reguleerib solidaarset ravikindlustust (edaspidi ravikindlustus)."
    )


# The excise act's temporary rates of the 2020 emergency, valid until 30 April
# 2022: afterwards the gazette removes the text and adds «kehtis kuni» to the
# note, whose in-force date stays 1 May 2020.
_EXCISE = """<?xml version="1.0" encoding="UTF-8"?>
<oigusakt xmlns="tyviseadus_1_10.02.2010">
  <metaandmed>
    <valjaandja>Riigikogu</valjaandja><dokumentLiik>seadus</dokumentLiik><tekstiliik>terviktekst</tekstiliik>
    <lyhend>ATKEAS</lyhend>
    <vastuvoetud><aktikuupaev>2002-12-04</aktikuupaev><joustumine>2003-04-01</joustumine></vastuvoetud>
    <kehtivus><kehtivuseAlgus>{start}</kehtivuseAlgus></kehtivus>
    <globaalID>{globaal_id}</globaalID>
    <terviktekstiGrupiID>163125</terviktekstiGrupiID>
  </metaandmed>
  <aktinimi><nimi><pealkiri>Alkoholi-, tubaka-, kütuse- ja elektriaktsiisi seadus</pealkiri></nimi></aktinimi>
  <sisu>
    <paragrahv id="para85b16">
      <paragrahvNr ylaIndeks="16">85</paragrahvNr>
      <kuvatavNr><![CDATA[§ 85<sup>16</sup>. ]]></kuvatavNr>
      <paragrahvPealkiri>Kütuse- ja elektriaktsiisi määrade muudatus</paragrahvPealkiri>
{body}
    </paragrahv>
  </sisu>
</oigusakt>
"""
_EXCISE_NOTE = """      <muutmismarge>
        <avaldamismarge><RTosa>RT I</RTosa><avaldamineKuupaev>2020-04-21</avaldamineKuupaev>
          <RTartikkel>1</RTartikkel><aktViide>121042020001</aktViide></avaldamismarge>
        <joustumine>2020-05-01</joustumine>{words}
      </muutmismarge>"""
EXCISE_2022_01 = _EXCISE.format(
    start="2022-01-01",
    globaal_id="130122021003",
    body="""      <loige id="para85b16lg1">
        <sisuTekst><tavatekst>Vabariigi Valitsuse 2020. aasta 12. märtsil väljakuulutatud eriolukorra tõttu
          kehtivad 2020. aasta 1. maist kuni 2022. aasta 30. aprillini järgmised aktsiisimäärad:</tavatekst>
        </sisuTekst>
        <alampunkt id="para85b16lg1p2">
          <alampunktNr>2</alampunktNr><kuvatavNr><![CDATA[2) ]]></kuvatavNr>
          <sisuTekst><tavatekst>diislikütuse aktsiisimäär on 372 eurot 1000 liitri diislikütuse kohta;</tavatekst>
          </sisuTekst>
        </alampunkt>
      </loige>
"""
    + _EXCISE_NOTE.format(words=""),
)
EXCISE_2022_07 = _EXCISE.format(
    start="2022-07-01",
    globaal_id="122052022003",
    body=_EXCISE_NOTE.format(words="\n        <tavatekst> - kehtis kuni 30.04.2022</tavatekst>"),
)


def test_a_temporary_provision_keeps_its_text_until_its_last_day():
    in_force = _units(_parse(EXCISE_2022_01, _ref("tt-163125/130122021003")))["para85b16"].versions[0]
    assert in_force.valid_from == date(2020, 5, 1)
    assert in_force.status is VersionStatus.IN_FORCE
    assert "2) diislikütuse aktsiisimäär on 372 eurot 1000 liitri diislikütuse kohta;" in in_force.texts[0].content

    expired = _units(_parse(EXCISE_2022_07, _ref("tt-163125/122052022003")))["para85b16"].versions[0]
    # A version of its own, from the day after the last one: on the note's
    # in-force date the emptied text would overwrite the rates of 2020-2022.
    assert expired.valid_from == date(2022, 5, 1)
    assert expired.source_version_id == "tt-163125/para85b16@2022-05-01"
    assert expired.status is VersionStatus.REPEALED
    assert expired.texts[0].content == (
        "§ 85¹⁶. Kütuse- ja elektriaktsiisi määrade muudatus\n"
        "[RT I, 21.04.2020, 1 - jõust. 01.05.2020 - kehtis kuni 30.04.2022]"
    )


# ---------------------------------------------------------------------------
# A paragraph amended twice between two sampled versions
# ---------------------------------------------------------------------------

# The Family Benefits Act around the child allowance of § 17: 80 euros and the
# age of 19 from 1 February 2023, lõige 2 reworded on 1 July 2023. The versions
# of 1 January and 1 July 2023 are sampled; the one of 1 February is passed over.
PHS_ROWS = [
    _search_row(122122021020, 1035395, "2022-01-01", "2022-03-31", title="Perehüvitiste seadus"),
    _search_row(131032022013, 1035395, "2022-04-01", "2022-06-16", title="Perehüvitiste seadus"),
    _search_row(107062022002, 1035395, "2022-06-17", "2022-06-30", title="Perehüvitiste seadus"),
    _search_row(107062022003, 1035395, "2022-07-01", "2023-01-31", title="Perehüvitiste seadus"),
    _search_row(111012023009, 1035395, "2023-02-01", "2023-06-30", title="Perehüvitiste seadus"),
    _search_row(130062023051, 1035395, "2023-07-01", "2023-12-31", title="Perehüvitiste seadus"),
]

_PHS = """<?xml version="1.0" encoding="UTF-8"?>
<oigusakt xmlns="tyviseadus_1_10.02.2010">
  <metaandmed>
    <valjaandja>Riigikogu</valjaandja><dokumentLiik>seadus</dokumentLiik><tekstiliik>terviktekst</tekstiliik>
    <lyhend>PHS</lyhend>
    <vastuvoetud><aktikuupaev>2016-06-15</aktikuupaev><joustumine>2017-01-01</joustumine></vastuvoetud>
    <kehtivus><kehtivuseAlgus>{start}</kehtivuseAlgus><kehtivuseLopp>{end}</kehtivuseLopp></kehtivus>
    <globaalID>{globaal_id}</globaalID>
    <terviktekstiGrupiID>1035395</terviktekstiGrupiID>
  </metaandmed>
  <aktinimi><nimi><pealkiri>Perehüvitiste seadus</pealkiri></nimi></aktinimi>
  <sisu>
    <paragrahv id="para17">
      <paragrahvNr>17</paragrahvNr><kuvatavNr><![CDATA[§ 17. ]]></kuvatavNr>
      <paragrahvPealkiri>Lapsetoetus</paragrahvPealkiri>
      <loige id="para17lg1">
        <loigeNr>1</loigeNr><kuvatavNr><![CDATA[(1)]]></kuvatavNr>
        <sisuTekst><tavatekst>Lapsetoetuse saamise õigus on igal lapsel sündimisest kuni 19-aastaseks
          saamiseni.</tavatekst></sisuTekst>
      </loige>
      <loige id="para17lg2">
        <loigeNr>2</loigeNr><kuvatavNr><![CDATA[(2)]]></kuvatavNr>
        <sisuTekst><tavatekst>Põhikoolis, gümnaasiumis või kutseõppe tasemeõppes õppival või {ministry}
          hallatava riigiasutuse statsionaarse õppega täienduskoolituse kursuse nimekirja arvatud keskhariduseta
          19-aastaseks saanud lapsel on õigus lapsetoetusele jooksva õppeaasta
          lõppemiseni.</tavatekst>{ministry_note}</sisuTekst>
      </loige>
      <loige id="para17lg3">
        <loigeNr>3</loigeNr><kuvatavNr><![CDATA[(3)]]></kuvatavNr>
        <sisuTekst><tavatekst>Lapsetoetuse suurus pere esimese ja teise lapse kohta on 80 eurot. Kolmanda ja iga
          järgmise lapse kohta on lapsetoetuse suurus 100 eurot.</tavatekst></sisuTekst>
        <muutmismarge>
          <avaldamismarge><RTosa>RT I</RTosa><avaldamineKuupaev>2023-01-11</avaldamineKuupaev>
            <RTartikkel>2</RTartikkel><aktViide>111012023002</aktViide></avaldamismarge>
          <joustumine>2023-02-01</joustumine>
          <tavatekst>, rakendatakse tagasiulatuvalt alates 01.01.2023</tavatekst>
        </muutmismarge>
      </loige>
    </paragrahv>
    <paragrahv id="para21">
      <paragrahvNr>21</paragrahvNr><kuvatavNr><![CDATA[§ 21. ]]></kuvatavNr>
      <paragrahvPealkiri>Lasterikka pere toetus</paragrahvPealkiri>
      <loige id="para21lg2">
        <loigeNr>2</loigeNr><kuvatavNr><![CDATA[(2)]]></kuvatavNr>
        <sisuTekst><tavatekst>Lasterikka pere toetuse suurus kolme kuni kuut last kasvatavale perele on 650
          eurot.</tavatekst></sisuTekst>
        <muutmismarge>
          <avaldamismarge><RTosa>RT I</RTosa><avaldamineKuupaev>2023-01-11</avaldamineKuupaev>
            <RTartikkel>2</RTartikkel><aktViide>111012023002</aktViide></avaldamismarge>
          <joustumine>2023-02-01</joustumine>
        </muutmismarge>
      </loige>
    </paragrahv>
  </sisu>
</oigusakt>
"""
PHS_2023_07 = _PHS.format(
    start="2023-07-01",
    end="2023-12-31",
    globaal_id="130062023051",
    ministry="Haridus- ja Teadusministeeriumi",
    ministry_note="""<muutmismarge>
          <avaldamismarge><RTosa>RT I</RTosa><avaldamineKuupaev>2023-06-30</avaldamineKuupaev>
            <RTartikkel>1</RTartikkel><aktViide>130062023001</aktViide></avaldamismarge>
          <joustumine>2023-07-01</joustumine>
        </muutmismarge>""",
)
PHS_2023_02 = _PHS.format(
    start="2023-02-01", end="2023-06-30", globaal_id="111012023009", ministry="Sotsiaalministeeriumi", ministry_note=""
)


def _phs_children():
    ref = _ref("tt-1035395", "version_index", lyhend="PHS", horizon="2026-11-27")
    return _parse(_search_payload(PHS_ROWS), ref).metadata["child_refs"]


def test_version_list_says_which_versions_it_passed_over():
    first, second, third = _phs_children()
    assert [child["source_id"] for child in (first, second, third)] == [
        "tt-1035395/122122021020",
        "tt-1035395/107062022003",
        "tt-1035395/130062023051",
    ]
    assert first["metadata"] == {}
    assert second["metadata"] == {
        "since": "2022-01-01",
        "between": [
            {"id": "131032022013", "start": "2022-04-01", "end": "2022-06-16"},
            {"id": "107062022002", "start": "2022-06-17", "end": "2022-06-30"},
        ],
    }
    assert third["metadata"] == {
        "since": "2022-07-01",
        "between": [{"id": "111012023009", "start": "2023-02-01", "end": "2023-06-30"}],
    }


def test_a_paragraph_amended_twice_between_samples_asks_for_the_version_in_between():
    july = _phs_children()[2]
    doc = _parse(PHS_2023_07, _ref(july["source_id"], **july["metadata"]))
    units = _units(doc)
    # § 17 as sampled: its last change, the rewording of lõige 2 on 1 July 2023.
    assert units["para17"].versions[0].valid_from == date(2023, 7, 1)
    # Its note on lõige 3 says it also changed on 1 February 2023. Without the
    # version of that day, the 60 euros of 2022 would stand until 1 July 2023.
    (child,) = doc.metadata["child_refs"]
    assert child["source_id"] == "tt-1035395/111012023009"
    assert child["source_type"] == "consolidation"
    assert child["metadata"] == {"since": "2022-07-01", "between": [], "until": {"para17": "2023-07-01"}}
    # § 21 changed once in the interval: its sampled version says it all.
    assert units["para21"].versions[0].valid_from == date(2023, 2, 1)

    (item,) = EeAdapter().expand(doc)
    assert item.ref.source_id == "tt-1035395/111012023009"
    assert item.ref.metadata["until"] == {"para17": "2023-07-01"}


def _phs_in_between():
    july = _phs_children()[2]
    (child,) = _parse(PHS_2023_07, _ref(july["source_id"], **july["metadata"])).metadata["child_refs"]
    return child


def test_the_version_in_between_is_closed_where_the_sampled_one_starts():
    child = _phs_in_between()
    doc = _parse(PHS_2023_02, _ref(child["source_id"], **child["metadata"]))
    between = _units(doc)["para17"].versions[0]
    assert between.valid_from == date(2023, 2, 1)
    assert between.valid_to == date(2023, 7, 1)
    assert between.status is VersionStatus.REPEALED
    assert between.source_version_id == "tt-1035395/para17@2023-02-01"
    assert "Sotsiaalministeeriumi hallatava" in between.texts[0].content
    assert "on 80 eurot." in between.texts[0].content
    # Nothing further back to ask for.
    assert "child_refs" not in doc.metadata


def test_the_version_in_between_gives_only_the_paragraphs_it_was_fetched_for():
    # It is loaded after the sampled versions. § 21 reads the same in both, one
    # version identity: loaded from here it would take this older text's
    # snapshot, and where the two readings differ, its older words.
    child = _phs_in_between()
    doc = _parse(PHS_2023_02, _ref(child["source_id"], **child["metadata"]))
    assert list(_units(doc)) == ["para17"]
    # Nor may it pass for the act's current text.
    assert "globaal_id" not in doc.instruments[0].metadata
    assert "url" not in doc.instruments[0].metadata
    assert doc.instruments[0].metadata["grupi_id"] == "1035395"


def test_a_version_in_between_without_the_paragraph_asked_for_loads_nothing():
    child = _phs_in_between()
    child["metadata"]["until"] = {"para99": "2023-07-01"}
    doc = _parse(PHS_2023_02, _ref(child["source_id"], **child["metadata"]))
    assert doc.instruments == []
    assert "problem" not in doc.metadata
    assert EeAdapter().expand(doc) == []


def test_a_version_sampled_first_asks_for_nothing():
    doc = _parse(PHS_2023_07, _ref("tt-1035395/130062023051"))
    assert "child_refs" not in doc.metadata
    assert list(_units(doc)) == ["para17", "para21"]


# ---------------------------------------------------------------------------
# Secondary legislation: a Government regulation, never amended
# ---------------------------------------------------------------------------

WAGE_PAYLOAD = """<?xml version="1.0" encoding="UTF-8"?>
<oigusakt id="19080ad1-6c81-4300-80c9-d66e23dc249d" xmlns="maarus_1_10.02.2010">
  <metaandmed>
    <valjaandja>Vabariigi Valitsus</valjaandja>
    <dokumentLiik>määrus</dokumentLiik>
    <tekstiliik>algtekst-terviktekst</tekstiliik>
    <vastuvoetud>
      <aktikuupaev>2024-12-19</aktikuupaev>
      <aktiNr>87</aktiNr>
    </vastuvoetud>
    <avaldamismarge><RTosa>RT I</RTosa><avaldamineKuupaev>2024-12-21</avaldamineKuupaev><RTaasta>2024</RTaasta>
      <RTartikkel>26</RTartikkel><aktViide>121122024026</aktViide></avaldamismarge><kehtivus>
      <kehtivuseAlgus>2025-01-01+02:00</kehtivuseAlgus>
    <kehtivuseLopp>2026-03-31+03:00</kehtivuseLopp></kehtivus>
    <globaalID>121122024026</globaalID>
    <terviktekstiGrupiID>1060164</terviktekstiGrupiID>
  </metaandmed>
  <aktinimi><nimi><pealkiri>Töötasu alammäära kehtestamine</pealkiri></nimi></aktinimi>
  <sisu>
    <preambul>
      <tavatekst>Määrus kehtestatakse </tavatekst>
      <viide>
        <kuvatavTekst><![CDATA[töölepingu seaduse]]></kuvatavTekst>
        <viideURID>
          <viideURI><![CDATA[./dyn=121122024026&id=102052024028!pr29lg5]]></viideURI>
        </viideURID>
      </viide>
      <tavatekst> § 29 lõike 5 alusel.</tavatekst>
    </preambul>
    <paragrahv id="para1">
      <paragrahvNr>1</paragrahvNr>
      <kuvatavNr><![CDATA[§ 1.]]></kuvatavNr>
      <paragrahvPealkiri>Töötasu alammäära kehtestamine</paragrahvPealkiri>
      <loige id="para1lg1">
        <loigeNr/>
        <kuvatavNr/>
        <sisuTekst>
          <tavatekst>Kehtestada tunnitasu alammääraks 5,31 eurot ja kuutasu alammääraks täistööajaga töötamise korral 886 eurot.</tavatekst>
        </sisuTekst>
      </loige>
    </paragrahv>
    <paragrahv id="para3">
      <paragrahvNr>3</paragrahvNr>
      <kuvatavNr><![CDATA[§ 3.]]></kuvatavNr>
      <paragrahvPealkiri>Määruse jõustumine</paragrahvPealkiri>
      <loige id="para3lg1">
        <loigeNr/>
        <kuvatavNr/>
        <sisuTekst>
          <tavatekst>Määrus jõustub 1. jaanuaril 2025. a.</tavatekst>
        </sisuTekst>
      </loige>
    </paragrahv>
  </sisu>
  <allkiri><allkirjastaja><ametinimetus>Peaminister</ametinimetus></allkirjastaja></allkiri>
</oigusakt>
"""


def test_a_government_regulation_is_cited_by_issuer_date_and_number():
    ref = _ref("tt-1060164/121122024026", repealed_from="2026-04-01")
    doc = _parse(WAGE_PAYLOAD, ref)
    instrument = doc.instruments[0]
    assert instrument.national_id == "tt-1060164"
    assert instrument.instrument_type == "vabariigi_valitsuse_maarus"
    assert instrument.title == {"et": "Töötasu alammäära kehtestamine"}
    assert instrument.adoption_date == date(2024, 12, 19)
    assert instrument.publication_date == date(2024, 12, 21)
    assert instrument.metadata["akti_nr"] == "87"
    assert instrument.metadata["avaldatud"] == "RT I, 21.12.2024, 26"

    units = _units(doc)
    assert list(units) == ["preambul", "para1", "para3"]
    # Every year's regulation has the same title; the citation tells them apart.
    assert units["para1"].citation == "Vabariigi Valitsuse 19.12.2024 määrus nr 87 § 1"
    assert units["para1"].versions[0].texts[0].content == (
        "§ 1. Töötasu alammäära kehtestamine\n"
        "Kehtestada tunnitasu alammääraks 5,31 eurot ja kuutasu alammääraks täistööajaga töötamise korral 886 eurot."
    )
    # The legal basis, its link flattened to the words it shows.
    assert units["preambul"].unit_type == "preambul"
    assert units["preambul"].versions[0].texts[0].content == (
        "Määrus kehtestatakse töölepingu seaduse § 29 lõike 5 alusel."
    )
    assert "dyn=" not in units["preambul"].versions[0].texts[0].content


def test_a_repealed_regulation_ends_on_the_day_its_successor_starts():
    doc = _parse(WAGE_PAYLOAD, _ref("tt-1060164/121122024026", repealed_from="2026-04-01"))
    for unit in doc.instruments[0].units:
        version = unit.versions[0]
        # An original text starts on its own first day in force.
        assert version.valid_from == date(2025, 1, 1)
        assert version.valid_to == date(2026, 4, 1)
        assert version.status is VersionStatus.REPEALED
        assert version.amendment_note == {"start_basis": "version_start"}
    assert doc.instruments[0].metadata["repealed_from"] == "2026-04-01"

    still_in_force = _parse(WAGE_PAYLOAD, _ref("tt-1060164/121122024026"))
    assert all(unit.versions[0].valid_to is None for unit in still_in_force.instruments[0].units)


def test_a_regulation_reached_by_its_bare_id_is_searched_by_title_kind_and_issuer():
    doc = _parse(WAGE_PAYLOAD, _ref("121122024026", "instrument"))
    assert doc.instruments == []
    (child,) = doc.metadata["child_refs"]
    assert child["source_id"] == "tt-1060164"
    # No abbreviation: a regulation has none.
    assert child["metadata"] == {
        "pealkiri": "Töötasu alammäära kehtestamine",
        "dokument": "määrus",
        "valjaandja": "Vabariigi Valitsus",
    }


# ---------------------------------------------------------------------------
# An amending act: no group of consolidated texts, read as published
# ---------------------------------------------------------------------------

AMENDING_PAYLOAD = """<?xml version="1.0" encoding="UTF-8"?>
<oigusakt id="32d7db13-89d3-4c18-a71b-fc01b33fc932" xmlns="muutmisseadus_1_10.02.2010">
  <metaandmed>
    <valjaandja>Riigikogu</valjaandja>
    <dokumentLiik>seadus</dokumentLiik>
    <tekstiliik>algtekst</tekstiliik>
    <vastuvoetud>
      <aktikuupaev>2023-06-20</aktikuupaev>
    </vastuvoetud>
    <avaldamismarge><RTosa>RT I</RTosa><avaldamineKuupaev>2023-06-30</avaldamineKuupaev><RTaasta>2023</RTaasta>
      <RTartikkel>107</RTartikkel><aktViide>130062023107</aktViide></avaldamismarge><kehtivus>
      <kehtivuseAlgus>2024-01-01</kehtivuseAlgus>
    </kehtivus>
    <globaalID>130062023107</globaalID>
  </metaandmed>
  <aktinimi><nimi>
    <pealkiri>Tulumaksuseaduse ja kaitseväeteenistuse seaduse muutmise seadus</pealkiri>
  </nimi></aktinimi>
  <sisu>
    <paragrahv id="para2">
      <paragrahvNr>2</paragrahvNr>
      <kuvatavNr><![CDATA[§ 2.]]></kuvatavNr>
      <paragrahvPealkiri>Tulumaksuseaduse muutmine</paragrahvPealkiri>
      <sisuTekst>
        <tavatekst>Tulumaksuseaduses tehakse järgmised muudatused:<reavahetus/></tavatekst>
      </sisuTekst>
      <sisuTekst>
        <HTMLKonteiner><![CDATA[<p><b>1)</b> paragrahvi 4 lõige 1 muudetakse ja sõnastatakse järgmiselt:</p>
<p>„(1) Tulumaksu määr, välja arvatud lõigetes 2 ja 5 ning § 43 lõikes 4 nimetatud juhtudel, on 22%.”;</p>
<p><b>2)</b> paragrahvi 4 lõige 1<sup>1</sup> muudetakse ja sõnastatakse järgmiselt:</p>
<p>„(1<sup>1</sup>) Paragrahvi 1 lõigetes 2, 3, 4 ja 6‒8 nimetatud maksuobjekti puhul jagatakse maksustatav summa enne maksumääraga korrutamist arvuga&#160;0,78.”;</p>]]></HTMLKonteiner>
      </sisuTekst>
    </paragrahv>
    <paragrahv id="para3">
      <paragrahvNr>3</paragrahvNr>
      <kuvatavNr><![CDATA[§ 3.]]></kuvatavNr>
      <paragrahvPealkiri>Seaduse jõustumine</paragrahvPealkiri>
      <loige id="para3lg1">
        <loigeNr>1</loigeNr>
        <kuvatavNr><![CDATA[(1)]]></kuvatavNr>
        <sisuTekst>
          <tavatekst>Käesolev seadus jõustub 2024. aasta 1. jaanuaril.</tavatekst>
        </sisuTekst>
      </loige>
    </paragrahv>
  </sisu>
</oigusakt>
"""


def test_an_amending_act_is_loaded_as_published_under_its_own_number():
    doc = _parse(AMENDING_PAYLOAD, _ref("130062023107", "instrument"))
    assert "child_refs" not in doc.metadata
    instrument = doc.instruments[0]
    assert instrument.national_id == "130062023107"
    assert instrument.metadata["as_published"] is True
    assert instrument.publication_date == date(2023, 6, 30)

    units = _units(doc)
    amendments = units["para2"]
    assert amendments.citation == "Tulumaksuseaduse ja kaitseväeteenistuse seaduse muutmise seadus § 2"
    version = amendments.versions[0]
    assert version.valid_from == date(2024, 1, 1)
    assert version.valid_to is None
    # It states what it changed, not what the law now reads: recorded with the version.
    assert version.amendment_note == {"start_basis": "version_start", "as_published": True}
    lines = version.texts[0].content.split("\n")
    assert lines[:3] == [
        "§ 2. Tulumaksuseaduse muutmine",
        "Tulumaksuseaduses tehakse järgmised muudatused:",
        "1) paragrahvi 4 lõige 1 muudetakse ja sõnastatakse järgmiselt:",
    ]
    assert lines[4] == "2) paragrahvi 4 lõige 1¹ muudetakse ja sõnastatakse järgmiselt:"
    assert lines[5].endswith("korrutamist arvuga 0,78.”;")


# ---------------------------------------------------------------------------
# Payloads with nothing to load
# ---------------------------------------------------------------------------

REPEAL_RECORD = """<?xml version="1.0" encoding="UTF-8"?>
<oigusakt xmlns="maarus_1_10.02.2010">
  <metaandmed>
    <valjaandja>Vabariigi Valitsus</valjaandja><dokumentLiik>määrus</dokumentLiik>
    <tekstiliik>terviktekst</tekstiliik>
    <kehtivus><kehtivuseAlgus>2026-04-01</kehtivuseAlgus></kehtivus>
    <globaalID>124032026007</globaalID>
    <terviktekstiGrupiID>1060164</terviktekstiGrupiID>
  </metaandmed>
  <aktinimi><nimi><pealkiri>Töötasu alammäära kehtestamine</pealkiri></nimi></aktinimi>
  <muutmismarge>
    <tavatekst>Kehtetu</tavatekst>
    <avaldamismarge><RTosa>RT I</RTosa><avaldamineKuupaev>2026-03-24</avaldamineKuupaev>
      <RTartikkel>5</RTartikkel><aktViide>124032026005</aktViide></avaldamismarge>
    <joustumine>2026-04-01</joustumine>
  </muutmismarge>
  <sisu/>
</oigusakt>
"""


def test_the_record_of_a_repeal_still_points_at_its_act():
    # The URL of a repealed act names this record: metadata and an empty <sisu/>.
    doc = _parse(REPEAL_RECORD, _ref("124032026007", "instrument"))
    assert doc.instruments == []
    assert doc.metadata["child_refs"][0]["source_id"] == "tt-1060164"


@pytest.mark.parametrize(
    ("payload", "status", "source_id", "problem"),
    [
        # The portal's application shell: what any unknown path answers, with 200.
        (b"<!doctype html>\n<html data-beasties-container><head><title>Riigi Teataja</title>", 200, "1", "not an act"),
        # An id that does not exist answers 500 with a JSON error; every attempt is archived.
        (b'{"path": "/api/v1/akt/199999999999/xml", "code": 500}', 500, "199999999999", "HTTP 500"),
        (b"<?xml version='1.0'?><oigusakt><metaandmed>", 200, "120122024005", "malformed XML"),
        (b"<!doctype html><html>", 200, "tt-161969", "did not answer a result list"),
        (REPEAL_RECORD.encode(), 200, "tt-1060164/124032026007", "no provision"),
    ],
)
def test_an_unusable_snapshot_is_reported_never_raised(payload, status, source_id, problem):
    # An archive replay (cli reparse) reads every snapshot, failed attempts
    # included, and must not stop on one.
    ref = _ref(source_id, "instrument")
    doc = _parse(payload, ref, status)
    assert doc.instruments == []
    assert problem in doc.metadata["problem"]
    # A live ingest does stop on it.
    with pytest.raises(RuntimeError, match="EE ingest stopped"):
        EeAdapter().expand(doc)


# ---------------------------------------------------------------------------
# Adapter wiring, resolver, portal URLs
# ---------------------------------------------------------------------------


def test_adapter_constructs_with_zero_args_and_declares_its_source():
    adapter = EeAdapter()
    assert adapter.jurisdiction == "EE"
    assert adapter.default_source_code == "EE-RT"
    assert adapter.source_code_for("120122024005") == "EE-RT"
    assert adapter.url_source is EE_URL_SOURCE
    assert dict(adapter.contributed_kinds)["other"].value == "other"


def test_resolver_maps_a_citation_onto_the_acts_version_list():
    (ref,) = EeResolver().resolve(CitationRef(jurisdiction="EE", citation="TuMS § 4 lg 1"), date(2025, 6, 1))
    assert ref.source_id == "tt-161969"
    assert ref.source_code == "EE-RT"
    assert ref.source_type == "version_index"
    assert ref.metadata["lyhend"] == "TuMS"
    assert ref.metadata["as_of"] == "2025-06-01"

    # The full title works too, and wins over a shorter act named inside it.
    (by_title,) = EeResolver().resolve(
        CitationRef(jurisdiction="EE", citation="Riikliku pensionikindlustuse seadus § 7"), date(2025, 6, 1)
    )
    assert by_title.source_id == "tt-153716"
    (folded,) = EeResolver().resolve(CitationRef(jurisdiction="EE", citation="toms § 12"), date(2025, 6, 1))
    assert folded.source_id == "tt-1056097"


def test_resolver_rejects_an_act_it_does_not_know():
    with pytest.raises(ValueError, match="Unknown EE act"):
        EeResolver().resolve(CitationRef(jurisdiction="EE", citation="Maamaksuseadus § 5"), date(2025, 6, 1))


def test_known_acts_have_distinct_abbreviations():
    labels = [label for label, _ in KNOWN_ACTS.values()]
    assert len(labels) == len(set(labels))
    assert KNOWN_ACTS[161969] == ("TuMS", "Tulumaksuseadus")


def test_canary_facts_cover_every_sampled_year():
    facts = EeAdapter().canary_facts()
    years = {fact.assert_latest_start_gte.year for fact in facts}
    assert years >= {2022, 2023, 2024, 2025, 2026}
    assert all(fact.reason for fact in facts)


@pytest.mark.parametrize(
    ("url", "found"),
    [
        ("https://www.riigiteataja.ee/akt/109072026066", "109072026066"),
        ("https://www.riigiteataja.ee/akt/120122024005?leiaKehtiv", "120122024005"),
        ("https://www.riigiteataja.ee/akt/13246182", "13246182"),
        ("109072026066", "109072026066"),
        # A translation's id starts with 5 and is not a text this adapter reads.
        ("530092025005", None),
        ("https://www.riigiteataja.ee/aktilisa/1090/7202/6066/lisa.pdf", None),
    ],
)
def test_url_source_finds_the_number_of_a_text(url, found):
    match = EE_URL_SOURCE.id_pattern.search(url)
    assert (match.group(0) if match else None) == found
    # The scout harvests with findall: it must return whole ids.
    assert EE_URL_SOURCE.id_pattern.findall(url) == ([found] if found else [])


def test_url_source_refuses_the_english_translation():
    url = "https://www.riigiteataja.ee/en/eli/530092025005/consolide"
    (pattern, hint), *_ = EE_URL_SOURCE.refusals
    assert pattern.search(url)
    assert "Estonian text" in hint
