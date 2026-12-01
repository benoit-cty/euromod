"""Parser and adapter tests for the Finnish Finlex payloads (inline fixtures).

Every fixture is cut from a real payload fetched on 2026-11-27 from
opendata.finlex.fi, by removing whole elements only: sections, subsections,
editors' notes that followed a removed element, cross-headings not directly
above a kept section, rows of the amendedBy table, commencement clauses, and
metadata the parser does not read (classification, noteEditorial,
manifestation). No text inside a kept element was touched; the
XML was re-indented and long lines wrapped. What a fixture leaves out is
therefore missing, never altered: a section shown with one subsection has
more in the source.
"""

from __future__ import annotations

import gzip
import json
from datetime import date
from uuid import uuid4

import pytest
from nomotheca_ingest.core.ir import CitationRef, Snapshot, SourceRef, VersionStatus
from nomotheca_ingest.countries.fi import akn
from nomotheca_ingest.countries.fi.adapter import FI_URL_SOURCE, FiAdapter
from nomotheca_ingest.countries.fi.parser import listed_versions, parse_finlex
from nomotheca_ingest.countries.fi.resolver import FiResolver, canary_facts
from nomotheca_ingest.countries.fi.versions import POLICY_DATES, select_versions
from nomotheca_ingest.countries.fi.wordings import ABSENT, UNKNOWN, Provisions, read_note, slot_key, vouched

# Tuloverolaki as version fin@20240702: the text once statute 702/2024, issued 5 December 2024 and in
# force from 1 January 2025, was written in.
TVL_2024_PAYLOAD = """
<akomaNtoso xmlns="http://docs.oasis-open.org/legaldocml/ns/akn/3.0"
xmlns:finlex="http://data.finlex.fi/schema/finlex">
<act contains="multipleVersions" name="main">
<meta>
<identification source="#organization_fi.finlex">
<FRBRWork><FRBRuri value="/akn/fi/act/statute-consolidated/1992/1535"/><FRBRalias name="eli"
value="http://data.finlex.fi/eli/sd/1992/1535/ajantasa"/><FRBRdate date="1992-12-30"
name="dateIssued"/><FRBRsubtype value="statute-consolidated"/><FRBRnumber value="1535"/><FRBRauthoritative
value="false"/></FRBRWork>
<FRBRExpression><FRBRuri value="/akn/fi/act/statute-consolidated/1992/1535/fin@20240702"/><FRBRalias name="eli"
value="http://data.finlex.fi/eli/sd/1992/1535/ajantasa/2024-12-05/fin"/><FRBRdate date="1992-12-30"
name="dateIssued"/><FRBRdate date="2026-10-09" name="dateConsolidated"/><FRBRversionNumber
value="20240702"/><FRBRlanguage language="fin"/></FRBRExpression>
</identification>
<references source="#organization_fi.finlex"><TLCOrganization eId="fi.ministry-of-finance"
href="/akn/ontology/organization/fi.ministry-of-finance" showAs="Valtiovarainministeriö"/><TLCConcept eId="act"
href="/akn/ontology/concept/statute/type-statute.act" showAs="Laki"/></references>
<proprietary
source="#organization_fi.finlex"><finlex:documentYear>1992</finlex:documentYear><finlex:administrativeBranch
refersTo="#fi.ministry-of-finance"/><finlex:typeStatute refersTo="#act"/><finlex:isInForce value="true"/>
<finlex:inForce><finlex:dateEntryIntoForce date="1993-01-01"/></finlex:inForce>
<finlex:amendedBy>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/2023/1194">1194/2023</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2024-01-01">1.1.2024</finlex:dateEntryIntoForce></finlex:inForce>
</finlex:statuteReference>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/2021/619">619/2021</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2021-07-01">1.7.2021</finlex:dateEntryIntoForce></finlex:inForce>
</finlex:statuteReference>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/2024/702">702/2024</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2025-01-01">1.1.2025</finlex:dateEntryIntoForce></finlex:inForce>
</finlex:statuteReference>
<finlex:statuteReference><finlex:ref
href="/akn/fi/act/statute/2009/1248">1248/2009</finlex:ref></finlex:statuteReference>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/2022/1123">1123/2022</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2023-01-01">1.1.2023</finlex:dateEntryIntoForce></finlex:inForce>
</finlex:statuteReference>
</finlex:amendedBy>
</proprietary>
</meta>
<preface><p><docNumber>1535/1992</docNumber><docTitle>Tuloverolaki</docTitle></p></preface>
<preamble>
<formula eId="enactingClause" name="enactingClause"><p>Eduskunnan päätöksen mukaisesti säädetään:</p></formula>
</preamble>
<body>
<hcontainer finlex:outline="Säädöksen teksti" name="statuteProvisionsWrapper">
<part eId="part_3"><num>III OSA</num><heading eId="part_3__heading">TULON VERONALAISUUS JA TULOSTA TEHTÄVÄT
VÄHENNYKSET</heading>
<chapter eId="part_3__chp_5"><num>5 luku</num><heading eId="part_3__chp_5__heading">Ansiotulosta tehtävät
vähennykset</heading>
<section eId="part_3__chp_5__sec_104v20210619" finlex:originalVersion="@20210619"
finlex:originalVersionLabel="29.6.2021/619"><num>104 §</num>
<content><p> 104 § on kumottu L:lla <ref href="#entryIntoForce_20210619">29.6.2021/619</ref>. </p></content>
</section>
<section eId="part_3__chp_5__sec_105av20240702" finlex:originalVersion="@20240702"
finlex:originalVersionLabel="5.12.2024/702"><num>105 a §</num>
<content><p> 105 a § on kumottu L:lla <ref href="#entryIntoForce_20240702">5.12.2024/702</ref>, joka tuli
voimaan 1.1.2025. Aiempi sanamuoto kuuluu: </p></content>
</section>
<section eId="part_3__chp_5__sec_105av20221123" finlex:originalVersion="@20221123"
finlex:originalVersionLabel="20.12.2022/1123"><num>105 a §</num><heading
eId="part_3__chp_5__sec_105av20221123__headingv20221123">Ansiotulovähennys</heading>
<subsection eId="part_3__chp_5__sec_105av20221123__subsec_1v20221123">
<content><p>Verovelvollisen puhtaasta ansiotulosta vähennetään verotuksen ansiotulovähennys. Vähennys lasketaan
verovelvollisen ansaitsemien veronalaisten palkkatulojen, muusta toiselle suoritetusta työstä, tehtävästä tai
palveluksesta saatujen ansiotulojen, ansiotulona pidettävien käyttökorvausten, ansiotulona verotettavan osingon,
jaettavan yritystulon ansiotulo-osuuden sekä yhtymän osakkaan elinkeinotoiminnan tai maatalouden
ansiotulo-osuuden perusteella.</p></content>
</subsection>
<subsection eId="part_3__chp_5__sec_105av20221123__subsec_2v20221123">
<content><p>Vähennys on 51 prosenttia 1 momentissa tarkoitettujen tulojen 2 500 euroa ylittävältä osalta tulojen
7 230 euron määrään saakka ja sen ylittävältä osalta 28 prosenttia. Vähennyksen enimmäismäärä on kuitenkin 3 570
euroa. Verovelvollisen puhtaan ansiotulon ylittäessä 14 000 euroa vähennyksen määrä pienenee 4,5 prosentilla
puhtaan ansiotulon 14 000 euroa ylittävältä osalta.</p></content>
</subsection>
</section>
<section eId="part_3__chp_5__sec_106v20240702" finlex:originalVersion="@20240702"
finlex:originalVersionLabel="5.12.2024/702"><num>106 §</num><heading
eId="part_3__chp_5__sec_106v20240702__headingv20240702">Perusvähennys</heading>
<subsection eId="part_3__chp_5__sec_106v20240702__subsec_1v20240702">
<content><p>Jos verovelvollisen luonnollisen henkilön puhdas ansiotulo edellä mainittujen vähennysten jälkeen ei
ole 4 115 euron määrää suurempi, siitä on vähennettävä tämän tulon määrä. Jos puhtaan ansiotulon määrä
mainittujen vähennysten jälkeen ylittää täyden perusvähennyksen määrän, vähennystä pienennetään 18 prosentilla
yli menevän tulon määrästä.</p></content>
</subsection>
</section>
<hcontainer eId="note_29" finlex:outline="huomautus" name="noteAuthorial">
<content><p> L:lla <ref href="/akn/fi/act/statute/2024/702">702/2024</ref> muutettu 106 § tuli voimaan 1.1.2025.
Aiempi sanamuoto kuuluu: </p></content>
</hcontainer>
<section eId="part_3__chp_5__sec_106v20231194" finlex:originalVersion="@20231194"
finlex:originalVersionLabel="21.12.2023/1194"><num>106 §</num><heading
eId="part_3__chp_5__sec_106v20231194__headingv20231194">Perusvähennys</heading>
<subsection eId="part_3__chp_5__sec_106v20231194__subsec_1v20231194">
<content><p>Jos verovelvollisen luonnollisen henkilön puhdas ansiotulo edellä mainittujen vähennysten jälkeen ei
ole 3 980 euron määrää suurempi, siitä on vähennettävä tämän tulon määrä. Jos puhtaan ansiotulon määrä
mainittujen vähennysten jälkeen ylittää täyden perusvähennyksen määrän, vähennystä pienennetään 18 prosentilla
yli menevän tulon määrästä.</p></content>
</subsection>
</section>
<hcontainer eId="note_30" finlex:outline="huomautus" name="noteAuthorial">
<content><p> L:lla <ref href="/akn/fi/act/statute/2023/1194">1194/2023</ref> muutettu 106 § tuli voimaan
1.1.2024. Aiempi sanamuoto kuuluu: </p></content>
</hcontainer>
<section eId="part_3__chp_5__sec_106v20221123" finlex:originalVersion="@20221123"
finlex:originalVersionLabel="20.12.2022/1123"><num>106 §</num><heading
eId="part_3__chp_5__sec_106v20221123__headingv20221123">Perusvähennys</heading>
<subsection eId="part_3__chp_5__sec_106v20221123__subsec_1v20221123">
<content><p>Jos verovelvollisen luonnollisen henkilön puhdas ansiotulo edellä mainittujen vähennysten jälkeen ei
ole 3 870 euron määrää suurempi, siitä on vähennettävä tämän tulon määrä. Jos puhtaan ansiotulon määrä
mainittujen vähennysten jälkeen ylittää täyden perusvähennyksen määrän, vähennystä pienennetään 18 prosentilla
yli menevän tulon määrästä.</p></content>
</subsection>
</section>
</chapter>
</part>
</hcontainer>
<hcontainer name="amendmentEntryIntoForceAndApplianceProvisions">
<hcontainer eId="entryIntoForce_20221123" name="entryIntoForce"><heading>20.12.2022/1123:</heading>
<content><p>Tämä laki tulee voimaan 1 päivänä tammikuuta 2023. Lain 9 a sekä 93 §:n 1 ja 2 momentti ovat
voimassa 31 päivään joulukuuta 2023.</p><p>Lakia sovelletaan ensimmäisen kerran vuodelta 2023 toimitettavassa
verotuksessa. Lain 82 §:n 2 momenttia sovelletaan 1 päivänä tammikuuta 2023 tai sen jälkeen maksettuihin
tunnustuspalkintoihin. Ennen 1 päivää tammikuuta 2023 maksettuihin tunnustuspalkintoihin sovelletaan lain
voimaan tullessa voimassa olleita säännöksiä.</p><p><ref href="/akn/fi/doc/government-proposal/2022/153">HE
153/2022</ref>, VaVM 28/2022, EV 170/2022 </p></content>
</hcontainer>
<hcontainer eId="entryIntoForce_20231194" name="entryIntoForce"><heading>21.12.2023/1194:</heading>
<content><p>Tämä laki tulee voimaan 1 päivänä tammikuuta 2024. Lain 9 a § on voimassa 31 päivään joulukuuta
2025.</p><p>Lakia sovelletaan ensimmäisen kerran vuodelta 2024 toimitettavassa verotuksessa.</p><p><ref
href="/akn/fi/doc/government-proposal/2023/34">HE 34/2023</ref>, VaVM 8/2023, EV 46/2023 </p></content>
</hcontainer>
<hcontainer eId="entryIntoForce_20240702" name="entryIntoForce"><heading>5.12.2024/702:</heading>
<content><p>Tämä laki tulee voimaan 1 päivänä tammikuuta 2025. Lain 53 c § tulee voimaan 1 päivänä tammikuuta
2026. Lain 64 a § tulee voimaan 1 päivänä tammikuuta 2026 ja on voimassa 31 päivään joulukuuta 2029.
</p><p>Lakia sovelletaan ensimmäisen kerran vuodelta 2025 toimitettavassa verotuksessa. Lain 55 d §:ää
sovelletaan kuitenkin ensimmäisen kerran jo verovuodelta 2024 toimitettavassa verotuksessa. Lain 53 c ja 64 a
§:ää sovelletaan ensimmäisen kerran vuodelta 2026 toimitettavassa verotuksessa.</p><p><ref
href="/akn/fi/doc/government-proposal/2024/108">HE 108/2024</ref>, VaVM 16/2024, EV 118/2024 </p></content>
</hcontainer>
</hcontainer>
</body>
</act>
</akomaNtoso>
""".encode()

# The same act as version fin@20260873, the newest on 27 November 2026.
TVL_2026_PAYLOAD = """
<akomaNtoso xmlns="http://docs.oasis-open.org/legaldocml/ns/akn/3.0"
xmlns:finlex="http://data.finlex.fi/schema/finlex">
<act contains="multipleVersions" name="main">
<meta>
<identification source="#organization_fi.finlex">
<FRBRWork><FRBRuri value="/akn/fi/act/statute-consolidated/1992/1535"/><FRBRalias name="eli"
value="http://data.finlex.fi/eli/sd/1992/1535/ajantasa"/><FRBRdate date="1992-12-30"
name="dateIssued"/><FRBRsubtype value="statute-consolidated"/><FRBRnumber value="1535"/><FRBRauthoritative
value="false"/></FRBRWork>
<FRBRExpression><FRBRuri value="/akn/fi/act/statute-consolidated/1992/1535/fin@20260873"/><FRBRalias name="eli"
value="http://data.finlex.fi/eli/sd/1992/1535/ajantasa/2026-10-09/fin"/><FRBRdate date="1992-12-30"
name="dateIssued"/><FRBRdate date="2026-10-09" name="dateConsolidated"/><FRBRversionNumber
value="20260873"/><FRBRlanguage language="fin"/></FRBRExpression>
</identification>
<references source="#organization_fi.finlex"><TLCOrganization eId="fi.ministry-of-finance"
href="/akn/ontology/organization/fi.ministry-of-finance" showAs="Valtiovarainministeriö"/><TLCConcept eId="act"
href="/akn/ontology/concept/statute/type-statute.act" showAs="Laki"/></references>
<proprietary
source="#organization_fi.finlex"><finlex:documentYear>1992</finlex:documentYear><finlex:administrativeBranch
refersTo="#fi.ministry-of-finance"/><finlex:typeStatute refersTo="#act"/><finlex:isInForce value="true"/>
<finlex:inForce><finlex:dateEntryIntoForce date="1993-01-01"/></finlex:inForce>
<finlex:amendedBy>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/2026/393">393/2026</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2026-06-01">1.6.2026</finlex:dateEntryIntoForce></finlex:inForce>
</finlex:statuteReference>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/2022/1302">1302/2022</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2023-01-01">1.1.2023</finlex:dateEntryIntoForce></finlex:inForce>
</finlex:statuteReference>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/1999/1027">1027/1999</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2000-01-01">1.1.2000</finlex:dateEntryIntoForce></finlex:inForce>
</finlex:statuteReference>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/2021/619">619/2021</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2021-07-01">1.7.2021</finlex:dateEntryIntoForce></finlex:inForce>
</finlex:statuteReference>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/2013/1237">1237/2013</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2014-01-01">1.1.2014</finlex:dateEntryIntoForce></finlex:inForce>
</finlex:statuteReference>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/2023/1194">1194/2023</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2024-01-01">1.1.2024</finlex:dateEntryIntoForce></finlex:inForce>
</finlex:statuteReference>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/2024/702">702/2024</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2025-01-01">1.1.2025</finlex:dateEntryIntoForce></finlex:inForce>
</finlex:statuteReference>
<finlex:statuteReference><finlex:ref
href="/akn/fi/act/statute/2009/1248">1248/2009</finlex:ref></finlex:statuteReference>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/2025/1141">1141/2025</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2026-01-01">1.1.2026</finlex:dateEntryIntoForce></finlex:inForce>
</finlex:statuteReference>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/2025/390">390/2025</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2026-01-01">1.1.2026</finlex:dateEntryIntoForce><finlex:dateInForceEnd
date="2026-12-31">31.12.2026</finlex:dateInForceEnd></finlex:inForce>
</finlex:statuteReference>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/2016/1323">1323/2016</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2017-01-01">1.1.2017</finlex:dateEntryIntoForce></finlex:inForce>
</finlex:statuteReference>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/2004/716">716/2004</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2004-08-15">15.8.2004</finlex:dateEntryIntoForce></finlex:inForce>
</finlex:statuteReference>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/2025/1086">1086/2025</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2025-12-08">8.12.2025</finlex:dateEntryIntoForce><finlex:dateInForceEnd
date="2027-12-31">31.12.2027</finlex:dateInForceEnd></finlex:inForce>
</finlex:statuteReference>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/2022/1123">1123/2022</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2023-01-01">1.1.2023</finlex:dateEntryIntoForce></finlex:inForce>
</finlex:statuteReference>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/2026/873">873/2026</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2026-10-13">13.10.2026</finlex:dateEntryIntoForce></finlex:inForce>
</finlex:statuteReference>
</finlex:amendedBy>
</proprietary>
</meta>
<preface><p><docNumber>1535/1992</docNumber><docTitle>Tuloverolaki</docTitle></p></preface>
<preamble>
<formula eId="enactingClause" name="enactingClause"><p>Eduskunnan päätöksen mukaisesti säädetään:</p></formula>
</preamble>
<body>
<hcontainer finlex:outline="Säädöksen teksti" name="statuteProvisionsWrapper">
<part eId="part_2"><num>II OSA</num><heading eId="part_2__heading">VEROVELVOLLISUUS</heading>
<chapter eId="part_2__chp_1"><num>1 luku</num><heading eId="part_2__chp_1__heading">Verovelvollisuuden
alueellinen ulottuvuus</heading>
<section eId="part_2__chp_1__sec_9av20250390" finlex:originalVersion="@20250390"
finlex:originalVersionLabel="27.6.2025/390"><num>9 a §</num><heading
eId="part_2__chp_1__sec_9av20250390__headingv20250390">Määräaikainen vuonna 2026 sovellettava
rahastopoikkeus</heading>
<subsection eId="part_2__chp_1__sec_9av20250390__subsec_1v20250390">
<content><p> Vuodelta 2026 toimitettavassa verotuksessa ei kuitenkaan sovelleta 9 §:n 1 momentin 1 kohtaa ja 8
momenttia toisessa Euroopan talousalueeseen kuuluvassa valtiossa perustettuun tai rekisteröityyn
sijoitusrahastolain <ref href="/akn/fi/act/statute-consolidated/2019/213#chp_1__sec_2">(213/2019) 1 luvun 2
§:n</ref> 1 momentin 17 kohdassa tarkoitettuun yhteissijoitusyritykseen eikä toisessa Euroopan talousalueeseen
kuuluvassa valtiossa perustettuun tai rekisteröityyn vaihtoehtorahastojen hoitajista annetun lain 2 luvun 1
§:ssä tarkoitettuun vaihtoehtorahastoon. </p></content>
</subsection>
</section>
<hcontainer eId="note_4" finlex:outline="huomautus" name="noteAuthorial">
<content><p> L:lla <ref href="/akn/fi/act/statute/2025/390">390/2025</ref> lisätty 9 a § on väliaikaisesti
voimassa 1.1.2026–31.12.2026. </p></content>
</hcontainer>
<section eId="part_2__chp_1__sec_9av20231194" finlex:originalVersion="@20231194"
finlex:originalVersionLabel="21.12.2023/1194"><num>9 a §</num><heading
eId="part_2__chp_1__sec_9av20231194__headingv20231194">Määräaikainen vuosina 2024 ja 2025 sovellettava
rahastopoikkeus</heading>
<subsection eId="part_2__chp_1__sec_9av20231194__subsec_1v20231194">
<content><p> Vuosilta 2024 ja 2025 toimitettavassa verotuksessa ei kuitenkaan sovelleta 9 §:n 1 momentin 1
kohtaa ja 8 momenttia toisessa Euroopan talousalueeseen kuuluvassa valtiossa perustettuun tai rekisteröityyn,
sijoitusrahastolain <ref href="/akn/fi/act/statute-consolidated/2019/213#chp_1__sec_2">(213/2019) 1 luvun 2
§:n</ref> 1 momentin 17 kohdassa tarkoitettuun yhteissijoitusyritykseen sekä toisessa Euroopan talousalueeseen
kuuluvassa valtiossa perustettuun tai rekisteröityyn, vaihtoehtorahastojen hoitajista annetun lain 2 luvun 1
§:ssä tarkoitettuun vaihtoehtorahastoon. </p></content>
</subsection>
</section>
<hcontainer eId="note_5" finlex:outline="huomautus" name="noteAuthorial">
<content><p> L:lla <ref href="/akn/fi/act/statute/2023/1194">1194/2023</ref> lisätty 9 a § oli väliaikaisesti
voimassa 1.1.2024–31.12.2025. </p></content>
</hcontainer>
</chapter>
</part>
<part eId="part_3"><num>III OSA</num><heading eId="part_3__heading">TULON VERONALAISUUS JA TULOSTA TEHTÄVÄT
VÄHENNYKSET</heading>
<chapter eId="part_3__chp_2"><num>2 luku</num><heading eId="part_3__chp_2__heading">Pääomatulon
veronalaisuus</heading>
<section eId="part_3__chp_2__sec_33bv20040716" finlex:originalVersion="@20040716"
finlex:originalVersionLabel="30.7.2004/716"><num>33 b §</num><heading
eId="part_3__chp_2__sec_33bv20040716__headingv20040716">Muusta kuin julkisesti noteeratusta yhtiöstä saatu
osinko</heading>
<subsection eId="part_3__chp_2__sec_33bv20040716__subsec_1v20251086" finlex:originalVersion="@20251086"
finlex:originalVersionLabel="5.12.2025/1086">
<content><p> Muusta kuin julkisesti noteeratusta yhtiöstä saadusta osingosta 25 prosenttia on veronalaista
pääomatuloa ja 75 prosenttia verovapaata tuloa siihen määrään saakka, joka vastaa varojen arvostamisesta
verotuksessa annetussa laissa <ref href="/akn/fi/act/statute-consolidated/2005/1142">(1142/2005)</ref>
tarkoitetulle osakkeen verovuoden matemaattiselle arvolle laskettua kahdeksan prosentin vuotuista tuottoa. Siltä
osin kuin verovelvollisen saamien tällaisten osinkojen määrä ylittää 150 000 euroa, osingoista 85 prosenttia on
pääomatuloa ja 15 prosenttia verovapaata tuloa. Jos osinkoa jakava yhtiö on hankkinut osakkeita 1 päivänä
tammikuuta 2017 tai sen jälkeen elinkeinotulon verottamisesta annetun lain 52 f §:n mukaisessa osakevaihdossa ja
osakevaihdon osapuolet ovat mainitun pykälän 5 momentin mukaisesti etuyhteydessä toisiinsa, eikä osakkeen
verovuoden matemaattista arvoa vahvistettaessa ole sovellettu varojen arvostamisesta verotuksessa annetun lain 3
§:n 9 momenttia, lasketaan kahdeksan prosentin vuotuinen tuotto osakkeen verovuoden matemaattiselle arvolle
oikaistuna osakevaihdossa hankittujen osakkeiden mainitun lain 3 §:n 9 momentin mukaisella arvolla.
</p></content>
</subsection>
<hcontainer eId="note_14" finlex:outline="huomautus" name="noteAuthorial">
<content><p> L:lla <ref href="/akn/fi/act/statute/2025/1086">1086/2025</ref> muutettu 1 momentti on
väliaikaisesti voimassa 8.12.2025–31.12.2027. Aiempi sanamuoto kuuluu: </p></content>
</hcontainer>
<subsection eId="part_3__chp_2__sec_33bv20040716__subsec_1v20131237" finlex:originalVersion="@20131237"
finlex:originalVersionLabel="30.12.2013/1237">
<content><p> Muusta kuin julkisesti noteeratusta yhtiöstä saadusta osingosta 25 prosenttia on veronalaista
pääomatuloa ja 75 prosenttia verovapaata tuloa siihen määrään saakka, joka vastaa varojen arvostamisesta
verotuksessa annetussa laissa <ref href="/akn/fi/act/statute-consolidated/2005/1142">(1142/2005)</ref>
tarkoitetulle osakkeen verovuoden matemaattiselle arvolle laskettua kahdeksan prosentin vuotuista tuottoa. Siltä
osin kuin verovelvollisen saamien tällaisten osinkojen määrä ylittää 150 000 euroa, osingoista 85 prosenttia on
pääomatuloa ja 15 prosenttia verovapaata tuloa. </p></content>
</subsection>
</section>
</chapter>
<chapter eId="part_3__chp_4"><num>4 luku</num><heading eId="part_3__chp_4__heading">Ansiotulon
veronalaisuus</heading>
<section eId="part_3__chp_4__sec_61av19991027" finlex:originalVersion="@19991027"
finlex:originalVersionLabel="12.11.1999/1027"><num>61 a §</num><heading
eId="part_3__chp_4__sec_61av19991027__headingv19991027">Viivästyskorotus</heading>
<subsection eId="part_3__chp_4__sec_61av19991027__subsec_1v19991027">
<content><p> Lakisääteisen eläkkeen, tapaturmavakuutuslain <ref
href="/akn/fi/act/statute-consolidated/1948/608">(608/1948)</ref>, potilasvahinkolain <ref
href="/akn/fi/act/statute-consolidated/1986/585">(585/1986)</ref> tai liikennevakuutuslain <ref
href="/akn/fi/act/statute-consolidated/1959/279">(279/1959)</ref> mukaisen korvauksen taikka lakisääteisen
sosiaalietuuden, eläkesäätiön tai vakuutuslaitoksen vapaaehtoisen lisäetuuden viivästymisen vuoksi maksettava
korotus katsotaan verotuksessa samaksi tuloksi kuin se tulo, johon se liittyy. Edellä mainitun verovapaan
suorituksen viivästymisen vuoksi maksettava korotus on verovapaa. </p></content>
</subsection>
</section>
<hcontainer eId="note_37" finlex:outline="huomautus" name="noteAuthorial">
<content><p> TapaturmavakuutusL <ref href="/akn/fi/act/statute-consolidated/1948/608">608/1948</ref> on kumottu
Työtapaturma- ja ammattitautiL:lla <ref href="/akn/fi/act/statute-consolidated/2015/459">459/2015</ref>.
PotilasvahinkoL <ref href="/akn/fi/act/statute-consolidated/1986/585">585/1986</ref> on kumottu
PotilasvakuutusL:lla <ref href="/akn/fi/act/statute-consolidated/2019/948">948/2019</ref>. LiikennevakuutusL
<ref href="/akn/fi/act/statute-consolidated/1959/279">279/1959</ref> on kumottu LiikennevakuutusL:lla <ref
href="/akn/fi/act/statute-consolidated/2016/460">460/2016</ref>. </p></content>
</hcontainer>
</chapter>
<chapter eId="part_3__chp_5"><num>5 luku</num><heading eId="part_3__chp_5__heading">Ansiotulosta tehtävät
vähennykset</heading>
<section eId="part_3__chp_5__sec_105av20240702" finlex:originalVersion="@20240702"
finlex:originalVersionLabel="5.12.2024/702"><num>105 a §</num>
<content><p> 105 a § on kumottu L:lla <ref href="#entryIntoForce_20240702">5.12.2024/702</ref>, joka tuli
voimaan 1.1.2025. Aiempi sanamuoto kuuluu: </p></content>
</section>
<section eId="part_3__chp_5__sec_105av20221123" finlex:originalVersion="@20221123"
finlex:originalVersionLabel="20.12.2022/1123"><num>105 a §</num><heading
eId="part_3__chp_5__sec_105av20221123__headingv20221123">Ansiotulovähennys</heading>
<subsection eId="part_3__chp_5__sec_105av20221123__subsec_1v20221123">
<content><p>Verovelvollisen puhtaasta ansiotulosta vähennetään verotuksen ansiotulovähennys. Vähennys lasketaan
verovelvollisen ansaitsemien veronalaisten palkkatulojen, muusta toiselle suoritetusta työstä, tehtävästä tai
palveluksesta saatujen ansiotulojen, ansiotulona pidettävien käyttökorvausten, ansiotulona verotettavan osingon,
jaettavan yritystulon ansiotulo-osuuden sekä yhtymän osakkaan elinkeinotoiminnan tai maatalouden
ansiotulo-osuuden perusteella.</p></content>
</subsection>
<subsection eId="part_3__chp_5__sec_105av20221123__subsec_2v20221123">
<content><p>Vähennys on 51 prosenttia 1 momentissa tarkoitettujen tulojen 2 500 euroa ylittävältä osalta tulojen
7 230 euron määrään saakka ja sen ylittävältä osalta 28 prosenttia. Vähennyksen enimmäismäärä on kuitenkin 3 570
euroa. Verovelvollisen puhtaan ansiotulon ylittäessä 14 000 euroa vähennyksen määrä pienenee 4,5 prosentilla
puhtaan ansiotulon 14 000 euroa ylittävältä osalta.</p></content>
</subsection>
</section>
<section eId="part_3__chp_5__sec_106v20251141" finlex:originalVersion="@20251141"
finlex:originalVersionLabel="5.12.2025/1141"><num>106 §</num><heading
eId="part_3__chp_5__sec_106v20251141__headingv20251141">Perusvähennys</heading>
<subsection eId="part_3__chp_5__sec_106v20251141__subsec_1v20251141">
<content><p>Jos verovelvollisen luonnollisen henkilön puhdas ansiotulo edellä mainittujen vähennysten jälkeen ei
ole 4 265 euron määrää suurempi, siitä on vähennettävä tämän tulon määrä. Jos puhtaan ansiotulon määrä
mainittujen vähennysten jälkeen ylittää täyden perusvähennyksen määrän, vähennystä pienennetään 18 prosentilla
yli menevän tulon määrästä.</p></content>
</subsection>
</section>
<hcontainer eId="note_66" finlex:outline="huomautus" name="noteAuthorial">
<content><p> L:lla <ref href="/akn/fi/act/statute/2025/1141">1141/2025</ref> muutettu 106 § tuli voimaan
1.1.2026. Aiempi sanamuoto kuuluu: </p></content>
</hcontainer>
<section eId="part_3__chp_5__sec_106v20240702" finlex:originalVersion="@20240702"
finlex:originalVersionLabel="5.12.2024/702"><num>106 §</num><heading
eId="part_3__chp_5__sec_106v20240702__headingv20240702">Perusvähennys</heading>
<subsection eId="part_3__chp_5__sec_106v20240702__subsec_1v20240702">
<content><p>Jos verovelvollisen luonnollisen henkilön puhdas ansiotulo edellä mainittujen vähennysten jälkeen ei
ole 4 115 euron määrää suurempi, siitä on vähennettävä tämän tulon määrä. Jos puhtaan ansiotulon määrä
mainittujen vähennysten jälkeen ylittää täyden perusvähennyksen määrän, vähennystä pienennetään 18 prosentilla
yli menevän tulon määrästä.</p></content>
</subsection>
</section>
<hcontainer eId="note_67" finlex:outline="huomautus" name="noteAuthorial">
<content><p> L:lla <ref href="/akn/fi/act/statute/2024/702">702/2024</ref> muutettu 106 § tuli voimaan 1.1.2025.
Aiempi sanamuoto kuuluu: </p></content>
</hcontainer>
<section eId="part_3__chp_5__sec_106v20231194" finlex:originalVersion="@20231194"
finlex:originalVersionLabel="21.12.2023/1194"><num>106 §</num><heading
eId="part_3__chp_5__sec_106v20231194__headingv20231194">Perusvähennys</heading>
<subsection eId="part_3__chp_5__sec_106v20231194__subsec_1v20231194">
<content><p>Jos verovelvollisen luonnollisen henkilön puhdas ansiotulo edellä mainittujen vähennysten jälkeen ei
ole 3 980 euron määrää suurempi, siitä on vähennettävä tämän tulon määrä. Jos puhtaan ansiotulon määrä
mainittujen vähennysten jälkeen ylittää täyden perusvähennyksen määrän, vähennystä pienennetään 18 prosentilla
yli menevän tulon määrästä.</p></content>
</subsection>
</section>
</chapter>
</part>
<part eId="part_6"><num>VI OSA</num><heading eId="part_6__heading">VERO</heading>
<chapter eId="part_6__chp_1"><num>1 luku</num><heading eId="part_6__chp_1__heading">Valtionvero ja yhteisön
tulovero</heading><crossHeading eId="part_6__chp_1__crossHeading">Yleisiä säännöksiä</crossHeading>
<section eId="part_6__chp_1__sec_124"><num>124 §</num><heading eId="part_6__chp_1__sec_124__headingv19980533"
finlex:originalVersion="@19980533" finlex:originalVersionLabel="10.7.1998/533"> Veron määräytyminen <ref
href="#entryIntoForce_19980533">(10.7.1998/533)</ref></heading>
<subsection eId="part_6__chp_1__sec_124__subsec_2v20161323" finlex:originalVersion="@20161323"
finlex:originalVersionLabel="21.12.2016/1323">
<content><p> Pääomatulosta suoritetaan tuloveroa 30 prosenttia (<i>pääomatulon tuloveroprosentti</i>). Siltä
osin kuin verovelvollisen verotettavan pääomatulon määrä ylittää 30 000 euroa, pääomatulosta suoritetaan veroa
34 prosenttia (<i>pääomatulon korotettu tuloveroprosentti</i>). Yhteisön tuloveroprosentti on 20. Yhteisetuuden
tuloveroprosentti on 26,5. Yhteisöjen ja yhteisetuuksien veron jakautumisesta eri veronsaajien kesken säädetään
verontilityslaissa. </p></content>
</subsection>
<subsection eId="part_6__chp_1__sec_124__subsec_3v20260393" finlex:originalVersion="@20260393"
finlex:originalVersionLabel="22.5.2026/393">
<content><p>Edellä 21 §:n 1 momentissa tarkoitetun osittain verovapaan yhteisön ja 18 §:n 3 momentissa
tarkoitetun tiekunnan sekä yleishyödyllisen yhteisön kiinteistöstä saadun tulon tuloveroprosentti on
4,66.</p></content>
</subsection>
<hcontainer eId="note_69" finlex:outline="huomautus" name="noteAuthorial">
<content><p> L:lla <ref href="/akn/fi/act/statute/2026/393">393/2026</ref> muutettu 3 momentti tuli voimaan
1.6.2026. Aiempi sanamuoto kuuluu: </p></content>
</hcontainer>
<subsection eId="part_6__chp_1__sec_124__subsec_3v20240702" finlex:originalVersion="@20240702"
finlex:originalVersionLabel="5.12.2024/702">
<content><p>Edellä 21 §:n 1 momentissa tarkoitetun osittain verovapaan yhteisön ja 18 §:n 3 momentissa
tarkoitetun tiekunnan sekä yleishyödyllisen yhteisön kiinteistöstä saadun tulon tuloveroprosentti on
4,67.</p></content>
</subsection>
<hcontainer eId="note_70" finlex:outline="huomautus" name="noteAuthorial">
<content><p> L:lla <ref href="/akn/fi/act/statute/2024/702">702/2024</ref> muutettu 3 momentti tuli voimaan
1.1.2025. Aiempi sanamuoto kuuluu: </p></content>
</hcontainer>
<subsection eId="part_6__chp_1__sec_124__subsec_3v20221302" finlex:originalVersion="@20221302"
finlex:originalVersionLabel="29.12.2022/1302">
<content><p>Edellä 21 §:n 1 momentissa tarkoitetun osittain verovapaan yhteisön ja 18 §:n 3 momentissa
tarkoitetun tiekunnan sekä yleishyödyllisen yhteisön kiinteistöstä saadun tulon tuloveroprosentti on
4,68.</p></content>
</subsection>
</section>
</chapter>
</part>
</hcontainer>
<hcontainer name="amendmentEntryIntoForceAndApplianceProvisions">
<hcontainer eId="entryIntoForce_19980533" name="entryIntoForce"><heading>10.7.1998/533:</heading>
<content><p>Tämä laki tulee voimaan 1 päivänä elokuuta 1998.</p><p><ref
href="/akn/fi/doc/government-proposal/1998/54">HE 54/1998</ref>, VaVM 18/1998, <a
href="https://www.eduskunta.fi/valtiopaivaasiakirjat/EV+75/1998">EV 75/1998</a></p></content>
</hcontainer>
<hcontainer eId="entryIntoForce_20161323" name="entryIntoForce"><heading>21.12.2016/1323:</heading>
<content><p>Tämä laki tulee voimaan 1 päivänä tammikuuta 2017.</p><p>Tätä lakia sovelletaan ensimmäisen kerran
vuodelta 2017 toimitettavassa verotuksessa.</p><p><ref href="/akn/fi/doc/government-proposal/2016/176">HE
176/2016</ref>, VaVM 29/2016, <a href="https://www.eduskunta.fi/valtiopaivaasiakirjat/EV+209/2016">EV
209/2016</a></p></content>
</hcontainer>
<hcontainer eId="entryIntoForce_20231194" name="entryIntoForce"><heading>21.12.2023/1194:</heading>
<content><p>Tämä laki tulee voimaan 1 päivänä tammikuuta 2024. Lain 9 a § on voimassa 31 päivään joulukuuta
2025.</p><p>Lakia sovelletaan ensimmäisen kerran vuodelta 2024 toimitettavassa verotuksessa.</p><p><ref
href="/akn/fi/doc/government-proposal/2023/34">HE 34/2023</ref>, VaVM 8/2023, <a
href="https://www.eduskunta.fi/valtiopaivaasiakirjat/EV+46/2023">EV 46/2023</a></p></content>
</hcontainer>
<hcontainer eId="entryIntoForce_20240702" name="entryIntoForce"><heading>5.12.2024/702:</heading>
<content><p>Tämä laki tulee voimaan 1 päivänä tammikuuta 2025. Lain 53 c § tulee voimaan 1 päivänä tammikuuta
2026. Lain 64 a § tulee voimaan 1 päivänä tammikuuta 2026 ja on voimassa 31 päivään joulukuuta 2029.</p><p>Lakia
sovelletaan ensimmäisen kerran vuodelta 2025 toimitettavassa verotuksessa. Lain 55 d §:ää sovelletaan kuitenkin
ensimmäisen kerran jo verovuodelta 2024 toimitettavassa verotuksessa. Lain 53 c ja 64 a §:ää sovelletaan
ensimmäisen kerran vuodelta 2026 toimitettavassa verotuksessa.</p><p><ref
href="/akn/fi/doc/government-proposal/2024/108">HE 108/2024</ref>, VaVM 16/2024, <a
href="https://www.eduskunta.fi/valtiopaivaasiakirjat/EV+118/2024">EV 118/2024</a></p></content>
</hcontainer>
<hcontainer eId="entryIntoForce_20250390" name="entryIntoForce"><heading>27.6.2025/390:</heading>
<content><p>Tämä laki tulee voimaan 1 päivänä tammikuuta 2026 ja on voimassa 31 päivään joulukuuta
2026.</p><p>Lakia sovelletaan vuodelta 2026 toimitettavassa verotuksessa.</p><p><ref
href="/akn/fi/doc/government-proposal/2025/59">HE 59/2025</ref>, VaVM 8/2025, <a
href="https://www.eduskunta.fi/valtiopaivaasiakirjat/EV+67/2025">EV 67/2025</a></p></content>
</hcontainer>
<hcontainer eId="entryIntoForce_20251086" name="entryIntoForce"><heading>5.12.2025/1086:</heading>
<content><p>Tämä laki tulee voimaan 8 päivänä joulukuuta 2025 ja on voimassa 31 päivään joulukuuta
2027.</p><p>Lakia sovelletaan 1 päivänä tammikuuta 2026 tai sen jälkeen nostettavissa oleviin
osinkoihin.</p><p><ref href="/akn/fi/doc/government-proposal/2025/125">HE 125/2025</ref>, VaVM 19/2025, <a
href="https://www.eduskunta.fi/valtiopaivaasiakirjat/EV+131/2025">EV 131/2025</a></p></content>
</hcontainer>
<hcontainer eId="entryIntoForce_20251141" name="entryIntoForce"><heading>5.12.2025/1141:</heading>
<content><p>Tämä laki tulee voimaan 1 päivänä tammikuuta 2026.</p><p>Lakia sovelletaan ensimmäisen kerran
vuodelta 2026 toimitettavassa verotuksessa. Lain 110 a §:ää sovelletaan ensimmäisen kerran lisäkauppahintaan,
jonka suorittamisvelvollisuus ja määrä vahvistuvat 1 päivänä tammikuuta 2026 tai sen jälkeen. Tätä aiemmin
vahvistuviin lisäkauppahintoihin sovelletaan lain voimaan tullessa voimassa olleita
säännöksiä.</p><p>Polkupyöräetuihin, joihin työnantaja ja työntekijä ovat sitoutuneet 23 päivänä huhtikuuta 2025
tai ennen tätä, sovelletaan lain voimaan tullessa voimassa ollutta 64 §:n 4 momenttia. Jos polkupyöräetu, johon
sovelletaan tämän lain voimaan tullessa voimassa ollutta 64 §:n 4 momenttia, on toteutettu leasingsopimuksella
tai muulla vastaavalla sopimusjärjestelyllä, säännöksiä sovelletaan kyseisen sopimuskauden loppuun saakka
kuitenkin enintään siihen asti, kun viisi vuotta on kulunut edun käyttöönotosta. Jos työnantaja omistaa
polkupyöräetuna olevan polkupyörän ja etuun sovelletaan tämän lain voimaan tullessa voimassa ollutta 64 §:n 4
momenttia, säännöksiä sovelletaan kyseisen pyörän käytölle ennen edun käyttöönottoa sovitun määräajan loppuun
saakka kuitenkin enintään siihen asti, kun viisi vuotta on kulunut edun käyttöönotosta.</p><p><ref
href="/akn/fi/doc/government-proposal/2025/98">HE 98/2025</ref>, VaVM 13/2025, <a
href="https://www.eduskunta.fi/valtiopaivaasiakirjat/EV+120/2025">EV 120/2025</a></p></content>
</hcontainer>
<hcontainer eId="entryIntoForce_20260873" name="entryIntoForce"><heading>9.10.2026/873:</heading>
<content><p>Tämä laki tulee voimaan 13 päivänä lokakuuta 2026. Sen 93 §:n 1 ja 4 momentti ovat voimassa 31
päivään joulukuuta 2026 ja niitä sovelletaan vuodelta 2026 toimitettavassa verotuksessa.</p><p>Lain 69 §:n 5–7
momenttia sovelletaan ensimmäisen kerran vuodelta 2026 toimitettavassa verotuksessa. Lain 127 f §:ää sovelletaan
vuosilta 2026 ja 2027 toimitettavissa verotuksissa. Lain 127 f §:ää sovelletaan myös ennen lain voimaantuloa
kotitalousvähennykseen oikeuttavasta työstä maksettuun suoritukseen, jos suoritus on tehty 1 päivänä tammikuuta
2026 tai sen jälkeen.</p><p><ref href="/akn/fi/doc/government-proposal/2026/113">HE 113/2026</ref>, VaVM
20/2026, <a href="https://www.eduskunta.fi/valtiopaivaasiakirjat/EV+122/2026">EV 122/2026</a></p></content>
</hcontainer>
</hcontainer>
</body>
</act>
</akomaNtoso>
""".encode()

# 104 § as version fin@20211360 printed it: repealed by a statute of June 2021 whose repeal only took
# effect in 2023, with the wording still in force.
SEC_104_OF_2021 = """
<akomaNtoso xmlns="http://docs.oasis-open.org/legaldocml/ns/akn/3.0"
xmlns:finlex="http://data.finlex.fi/schema/finlex">
<act contains="multipleVersions" name="main">
<meta>
<identification source="#organization_fi.finlex">
<FRBRWork><FRBRuri value="/akn/fi/act/statute-consolidated/1992/1535"/><FRBRalias name="eli"
value="http://data.finlex.fi/eli/sd/1992/1535/ajantasa"/><FRBRdate date="1992-12-30"
name="dateIssued"/><FRBRsubtype value="statute-consolidated"/><FRBRnumber value="1535"/><FRBRauthoritative
value="false"/></FRBRWork>
<FRBRExpression><FRBRuri value="/akn/fi/act/statute-consolidated/1992/1535/fin@20211360"/><FRBRalias name="eli"
value="http://data.finlex.fi/eli/sd/1992/1535/ajantasa/2021-12-30/fin"/><FRBRdate date="1992-12-30"
name="dateIssued"/><FRBRdate date="2026-10-09" name="dateConsolidated"/><FRBRversionNumber
value="20211360"/><FRBRlanguage language="fin"/></FRBRExpression>
</identification>
<references source="#organization_fi.finlex"><TLCOrganization eId="fi.ministry-of-finance"
href="/akn/ontology/organization/fi.ministry-of-finance" showAs="Valtiovarainministeriö"/><TLCConcept eId="act"
href="/akn/ontology/concept/statute/type-statute.act" showAs="Laki"/></references>
<proprietary
source="#organization_fi.finlex"><finlex:documentYear>1992</finlex:documentYear><finlex:administrativeBranch
refersTo="#fi.ministry-of-finance"/><finlex:typeStatute refersTo="#act"/><finlex:isInForce value="true"/>
<finlex:inForce><finlex:dateEntryIntoForce date="1993-01-01"/></finlex:inForce>
<finlex:amendedBy>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/2021/619">619/2021</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2021-07-01">1.7.2021</finlex:dateEntryIntoForce></finlex:inForce>
</finlex:statuteReference>
</finlex:amendedBy>
</proprietary>
</meta>
<preface><p><docNumber>1535/1992</docNumber><docTitle>Tuloverolaki</docTitle></p></preface>
<preamble>
<formula eId="enactingClause" name="enactingClause"><p>Eduskunnan päätöksen mukaisesti säädetään:</p></formula>
</preamble>
<body>
<hcontainer finlex:outline="Säädöksen teksti" name="statuteProvisionsWrapper">
<part eId="part_3"><num>III OSA</num><heading eId="part_3__heading">TULON VERONALAISUUS JA TULOSTA TEHTÄVÄT
VÄHENNYKSET</heading>
<chapter eId="part_3__chp_5"><num>5 luku</num><heading eId="part_3__chp_5__heading">Ansiotulosta tehtävät
vähennykset</heading>
<section eId="part_3__chp_5__sec_104v20210619" finlex:originalVersion="@20210619"
finlex:originalVersionLabel="29.6.2021/619"><num>104 §</num>
<content><p> 104 § on kumottu L:lla <ref href="#entryIntoForce_20210619">29.6.2021/619</ref> ja tulee voimaan
1.1.2023. Aiempi sanamuoto kuuluu: </p></content>
</section>
<section eId="part_3__chp_5__sec_104"><num>104 §</num><heading
eId="part_3__chp_5__sec_104__heading">Kunnallisverotuksen invalidivähennys</heading>
<subsection eId="part_3__chp_5__sec_104__subsec_3">
<content><p>Asetuksella annetaan tarkempia säännöksiä niistä perusteista, joiden mukaan haitta-aste
määritellään, sekä invalidivähennyksen saamiseksi esitettävästä selvityksestä.</p></content>
</subsection>
</section>
</chapter>
</part>
</hcontainer>
</body>
</act>
</akomaNtoso>
""".encode()

# Tuloverolaki fin@20221315, chapter 5: the four wordings of 105 a § are printed as two, then the two
# wordings of 105 §, then the other two.
INTERRUPTED_CHAIN_PAYLOAD = """
<akomaNtoso xmlns="http://docs.oasis-open.org/legaldocml/ns/akn/3.0"
xmlns:finlex="http://data.finlex.fi/schema/finlex">
<act contains="multipleVersions" name="main">
<meta>
<identification source="#organization_fi.finlex">
<FRBRWork><FRBRuri value="/akn/fi/act/statute-consolidated/1992/1535"/><FRBRalias name="eli"
value="http://data.finlex.fi/eli/sd/1992/1535/ajantasa"/><FRBRdate date="1992-12-30"
name="dateIssued"/><FRBRsubtype value="statute-consolidated"/><FRBRnumber value="1535"/><FRBRauthoritative
value="false"/></FRBRWork>
<FRBRExpression><FRBRuri value="/akn/fi/act/statute-consolidated/1992/1535/fin@20221315"/><FRBRalias name="eli"
value="http://data.finlex.fi/eli/sd/1992/1535/ajantasa/2022-12-29/fin"/><FRBRdate date="1992-12-30"
name="dateIssued"/><FRBRdate date="2026-10-09" name="dateConsolidated"/><FRBRversionNumber
value="20221315"/><FRBRlanguage language="fin"/></FRBRExpression>
</identification>
<references source="#organization_fi.finlex"><TLCOrganization eId="fi.ministry-of-finance"
href="/akn/ontology/organization/fi.ministry-of-finance" showAs="Valtiovarainministeriö"/><TLCConcept eId="act"
href="/akn/ontology/concept/statute/type-statute.act" showAs="Laki"/></references>
<proprietary
source="#organization_fi.finlex"><finlex:documentYear>1992</finlex:documentYear><finlex:administrativeBranch
refersTo="#fi.ministry-of-finance"/><finlex:typeStatute refersTo="#act"/><finlex:isInForce value="true"/>
<finlex:inForce><finlex:dateEntryIntoForce date="1993-01-01"/></finlex:inForce>
<finlex:amendedBy>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/2021/619">619/2021</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2021-07-01">1.7.2021</finlex:dateEntryIntoForce></finlex:inForce>
</finlex:statuteReference>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/1996/1126">1126/1996</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="1997-01-01">1.1.1997</finlex:dateEntryIntoForce></finlex:inForce>
</finlex:statuteReference>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/2007/1141">1141/2007</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2008-01-01">1.1.2008</finlex:dateEntryIntoForce></finlex:inForce>
</finlex:statuteReference>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/2022/1123">1123/2022</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2023-01-01">1.1.2023</finlex:dateEntryIntoForce></finlex:inForce>
</finlex:statuteReference>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/2022/1124">1124/2022</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2023-01-01">1.1.2023</finlex:dateEntryIntoForce></finlex:inForce>
</finlex:statuteReference>
</finlex:amendedBy>
</proprietary>
</meta>
<preface><p><docNumber>1535/1992</docNumber><docTitle>Tuloverolaki</docTitle></p></preface>
<preamble>
<formula eId="enactingClause" name="enactingClause"><p>Eduskunnan päätöksen mukaisesti säädetään:</p></formula>
</preamble>
<body>
<hcontainer finlex:outline="Säädöksen teksti" name="statuteProvisionsWrapper">
<part eId="part_3"><num>III OSA</num><heading eId="part_3__heading">TULON VERONALAISUUS JA TULOSTA TEHTÄVÄT
VÄHENNYKSET</heading>
<chapter eId="part_3__chp_5"><num>5 luku</num><heading eId="part_3__chp_5__heading">Ansiotulosta tehtävät
vähennykset</heading>
<section eId="part_3__chp_5__sec_105av20221123" finlex:originalVersion="@20221123"
finlex:originalVersionLabel="20.12.2022/1123"><num>105 a §</num><heading
eId="part_3__chp_5__sec_105av20221123__headingv20221123">Ansiotulovähennys</heading>
<subsection eId="part_3__chp_5__sec_105av20221123__subsec_2v20221123">
<content><p>Vähennys on 51 prosenttia 1 momentissa tarkoitettujen tulojen 2 500 euroa ylittävältä osalta tulojen
7 230 euron määrään saakka ja sen ylittävältä osalta 28 prosenttia. Vähennyksen enimmäismäärä on kuitenkin 3 570
euroa. Verovelvollisen puhtaan ansiotulon ylittäessä 14 000 euroa vähennyksen määrä pienenee 4,5 prosentilla
puhtaan ansiotulon 14 000 euroa ylittävältä osalta.</p></content>
</subsection>
</section>
<hcontainer eId="note_52" finlex:outline="huomautus" name="noteAuthorial">
<content><p> L:lla <ref href="/akn/fi/act/statute/2022/1123">1123/2022</ref> muutettu 105 a § tuli voimaan
1.1.2023. Aiempi sanamuoto kuuluu: </p></content>
</hcontainer>
<section eId="part_3__chp_5__sec_105av20221124" finlex:originalVersion="@20221124"
finlex:originalVersionLabel="20.12.2022/1124"><num>105 a §</num>
<content><p> 105 a § on kumottu L:lla <ref href="#entryIntoForce_20221124">20.12.2022/1124</ref>, joka tuli
voimaan 1.1.2023. Aiempi sanamuoto kuuluu: </p></content>
</section>
<section eId="part_3__chp_5__sec_105v20210619" finlex:originalVersion="@20210619"
finlex:originalVersionLabel="29.6.2021/619"><num>105 §</num><heading
eId="part_3__chp_5__sec_105v20210619__headingv20210619">Opintorahavähennys</heading>
<subsection eId="part_3__chp_5__sec_105v20210619__subsec_1v20210619">
<content><p>Jos verovelvollinen on saanut opintotukilaissa tarkoitettua opintorahaa, hänen puhtaasta
ansiotulostaan vähennetään opintorahavähennys. Sen täysi määrä on 2 600 euroa, kuitenkin enintään opintorahan
määrä. Vähennystä pienennetään 50 prosentilla siitä määrästä, jolla verovelvollisen puhtaan ansiotulon määrä
ylittää opintorahavähennyksen täyden määrän.</p></content>
</subsection>
</section>
<hcontainer eId="note_53" finlex:outline="huomautus" name="noteAuthorial">
<content><p> L:lla <ref href="/akn/fi/act/statute/2021/619">619/2021</ref> muutettu 105 § tuli voimaan 1.1.2023.
Aiempi sanamuoto kuuluu: </p></content>
</hcontainer>
<section eId="part_3__chp_5__sec_105v20071141" finlex:originalVersion="@20071141"
finlex:originalVersionLabel="7.12.2007/1141"><num>105 §</num><heading
eId="part_3__chp_5__sec_105v20071141__headingv20071141">Kunnallisverotuksen opintorahavähennys</heading>
<subsection eId="part_3__chp_5__sec_105v20071141__subsec_1v20071141">
<content><p>Jos verovelvollinen on saanut opintotukilaissa tarkoitettua opintorahaa, hänen puhtaasta
ansiotulostaan vähennetään kunnallisverotuksen opintorahavähennys. Sen täysi määrä on 2 600 euroa, kuitenkin
enintään opintorahan määrä. Vähennystä pienennetään 50 prosentilla siitä määrästä, jolla verovelvollisen puhtaan
ansiotulon määrä ylittää opintorahavähennyksen täyden määrän.</p></content>
</subsection>
</section>
<section eId="part_3__chp_5__sec_105av20210619" finlex:originalVersion="@20210619"
finlex:originalVersionLabel="29.6.2021/619"><num>105 a §</num><heading
eId="part_3__chp_5__sec_105av20210619__headingv20210619">Ansiotulovähennys</heading>
<subsection eId="part_3__chp_5__sec_105av20210619__subsec_2v20210619">
<content><p>Vähennys on 51 prosenttia 1 momentissa tarkoitettujen tulojen 2 500 euroa ylittävältä osalta tulojen
7 230 euron määrään saakka ja sen ylittävältä osalta 28 prosenttia. Vähennyksen enimmäismäärä on kuitenkin 3 570
euroa. Verovelvollisen puhtaan ansiotulon ylittäessä 16 000 euroa vähennyksen määrä pienenee 5,5 prosentilla
puhtaan ansiotulon 16 000 euroa ylittävältä osalta.</p></content>
</subsection>
</section>
<hcontainer eId="note_54" finlex:outline="huomautus" name="noteAuthorial">
<content><p> L:lla <ref href="/akn/fi/act/statute/2021/619">619/2021</ref> muutettu 105 a § tuli voimaan
1.1.2023. Aiempi sanamuoto kuuluu: </p></content>
</hcontainer>
<section eId="part_3__chp_5__sec_105av19961126" finlex:originalVersion="@19961126"
finlex:originalVersionLabel="20.12.1996/1126"><num>105 a §</num><heading
eId="part_3__chp_5__sec_105av19961126__headingv19961126">Kunnallisverotuksen ansiotulovähennys</heading>
<subsection eId="part_3__chp_5__sec_105av19961126__subsec_2v20071141" finlex:originalVersion="@20071141"
finlex:originalVersionLabel="7.12.2007/1141">
<content><p>Vähennys on 51 prosenttia 1 momentissa tarkoitettujen tulojen 2 500 euroa ylittävältä osalta tulojen
7 230 euron määrään saakka ja sen ylittävältä osalta 28 prosenttia. Vähennyksen enimmäismäärä on kuitenkin 3 570
euroa. Verovelvollisen puhtaan ansiotulon ylittäessä 14 000 euroa vähennyksen määrä pienenee 4,5 prosentilla
puhtaan ansiotulon 14 000 euroa ylittävältä osalta.</p></content>
</subsection>
</section>
</chapter>
</part>
</hcontainer>
</body>
</act>
</akomaNtoso>
""".encode()

# Lapsilisälaki fin@20221226, 7 §: the temporary fifth subsection of 2023 is printed after the fourth
# with an eId that says it is the first.
STRAY_EID_PAYLOAD = """
<akomaNtoso xmlns="http://docs.oasis-open.org/legaldocml/ns/akn/3.0"
xmlns:finlex="http://data.finlex.fi/schema/finlex">
<act contains="multipleVersions" name="main">
<meta>
<identification source="#organization_fi.finlex">
<FRBRWork><FRBRuri value="/akn/fi/act/statute-consolidated/1992/796"/><FRBRalias name="eli"
value="http://data.finlex.fi/eli/sd/1992/796/ajantasa"/><FRBRdate date="1992-08-21"
name="dateIssued"/><FRBRsubtype value="statute-consolidated"/><FRBRnumber value="796"/><FRBRauthoritative
value="false"/></FRBRWork>
<FRBRExpression><FRBRuri value="/akn/fi/act/statute-consolidated/1992/796/fin@20221226"/><FRBRalias name="eli"
value="http://data.finlex.fi/eli/sd/1992/796/ajantasa/2022-12-20/fin"/><FRBRdate date="1992-08-21"
name="dateIssued"/><FRBRdate date="2026-06-26" name="dateConsolidated"/><FRBRversionNumber
value="20221226"/><FRBRlanguage language="fin"/></FRBRExpression>
</identification>
<references source="#organization_fi.finlex"><TLCOrganization eId="fi.ministry-of-social-affairs-and-health"
href="/akn/ontology/organization/fi.ministry-of-social-affairs-and-health" showAs="Sosiaali- ja
terveysministeriö"/><TLCConcept eId="act" href="/akn/ontology/concept/statute/type-statute.act"
showAs="Laki"/></references>
<proprietary
source="#organization_fi.finlex"><finlex:documentYear>1992</finlex:documentYear><finlex:administrativeBranch
refersTo="#fi.ministry-of-social-affairs-and-health"/><finlex:typeStatute refersTo="#act"/><finlex:isInForce
value="true"/>
<finlex:inForce><finlex:dateEntryIntoForce date="1993-01-01"/></finlex:inForce>
<finlex:amendedBy>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/2022/559">559/2022</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2023-01-01">1.1.2023</finlex:dateEntryIntoForce></finlex:inForce>
</finlex:statuteReference>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/2022/1226">1226/2022</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2023-01-01">1.1.2023</finlex:dateEntryIntoForce><finlex:dateInForceEnd
date="2023-12-31">31.12.2023</finlex:dateInForceEnd></finlex:inForce>
</finlex:statuteReference>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/2019/1218">1218/2019</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2020-01-01">1.1.2020</finlex:dateEntryIntoForce></finlex:inForce>
</finlex:statuteReference>
</finlex:amendedBy>
</proprietary>
</meta>
<preface><p><docNumber>796/1992</docNumber><docTitle>Lapsilisälaki</docTitle></p></preface>
<preamble>
<formula eId="enactingClause" name="enactingClause"><p>Eduskunnan päätöksen mukaisesti säädetään:</p></formula>
</preamble>
<body>
<hcontainer finlex:outline="Säädöksen teksti" name="statuteProvisionsWrapper">
<section eId="sec_7v20191218" finlex:originalVersion="@20191218"
finlex:originalVersionLabel="4.12.2019/1218"><num>7 §</num><heading
eId="sec_7v20191218__headingv20191218">Lapsilisän määrä</heading>
<subsection eId="sec_7v20191218__subsec_1v20191218">
<content><p>Lapsilisä on lasta kohden 94,88 euroa kalenterikuukaudessa.</p></content>
</subsection>
<subsection eId="sec_7v20191218__subsec_2v20191218">
<content><p>Jos 6 §:ssä tarkoitetulla henkilöllä on oikeus nostaa lapsilisää useammasta kuin yhdestä lapsesta,
lapsilisän määrä on toisesta lapsesta 104,84 euroa, kolmannesta lapsesta 133,79 euroa, neljännestä lapsesta
163,24 euroa ja jokaisesta seuraavasta lapsesta 182,69 euroa kalenterikuukaudessa.</p></content>
</subsection>
<subsection eId="sec_7v20191218__subsec_3v20191218">
<content><p>Yksinhuoltajan lapsesta lapsilisä maksetaan korotettuna 63,30 eurolla kalenterikuukaudessa.
Yksinhuoltajalla tässä laissa tarkoitetaan lapsilisän nostamiseen oikeutettua henkilöä, joka ei lapsilisän
maksukuukauden alkaessa ole avioliitossa tai joka ennen maksukuukauden alkua on muuttanut puolisostaan erilleen
yhteiselämän lopettamiseksi. Yksinhuoltajana ei kuitenkaan pidetä henkilöä, joka avioliittoa solmimatta
jatkuvasti elää yhteisessä taloudessa avioliitonomaisissa olosuhteissa toisen henkilön kanssa.</p></content>
</subsection>
<subsection eId="sec_7v20191218__subsec_4v20220559" finlex:originalVersion="@20220559"
finlex:originalVersionLabel="8.7.2022/559">
<content><p>Jos lapsi on 11 §:n 1 momentissa tarkoitetulla tavalla laitos- tai perhehoidossa ja lapsilisä
maksetaan hyvinvointialueelle taikka jos lapsilisä 12 §:n 1 momentin nojalla maksetaan lapselle itselleen,
lapsilisä on 94,88 euroa kalenterikuukaudessa. Yksinhuoltajan lapsesta lapsilisä kuitenkin maksetaan korotettuna
63,30 eurolla kalenterikuukaudessa.</p></content>
</subsection>
<subsection eId="sec_7v20191218__subsec_1v20221226" finlex:originalVersion="@20221226"
finlex:originalVersionLabel="20.12.2022/1226">
<content><p>Poiketen siitä, mitä 3 ja 4 momentissa säädetään, yksinhuoltajan lapsesta maksettava korotus vuonna
2023 on 68,30 euroa kalenterikuukaudessa.</p></content>
</subsection>
<hcontainer eId="note_2" finlex:outline="huomautus" name="noteAuthorial">
<content><p> L:lla <ref href="/akn/fi/act/statute/2022/1226">1226/2022</ref> lisätty 5 momentti on
väliaikaisesti voimassa 1.1.2023–31.12.2023. </p></content>
</hcontainer>
</section>
</hcontainer>
<hcontainer name="amendmentEntryIntoForceAndApplianceProvisions">
<hcontainer eId="entryIntoForce_20221226" name="entryIntoForce"><heading>20.12.2022/1226:</heading>
<content><p>Tämä laki tulee voimaan 1 päivänä tammikuuta 2023 ja on voimassa 31 päivään joulukuuta
2023.</p><p>Tätä lakia sovelletaan vuodelta 2023 maksettavaan lapsilisään, vaikka se maksettaisiin tämän lain
voimassaolon päättymisen jälkeen.</p><p><ref href="/akn/fi/doc/government-proposal/2022/236">HE 236/2022</ref>,
StVM 30/2022, EV 174/2022 </p></content>
</hcontainer>
</hcontainer>
</body>
</act>
</akomaNtoso>
""".encode()

# Sairausvakuutuslaki fin@20220503: chapter 9 was replaced whole on 1 August 2022 (the family leave
# reform) and is printed in both wordings. 12 § of the old chapter has no counterpart in the new one.
REPLACED_CHAPTER_PAYLOAD = """
<akomaNtoso xmlns="http://docs.oasis-open.org/legaldocml/ns/akn/3.0"
xmlns:finlex="http://data.finlex.fi/schema/finlex">
<act contains="multipleVersions" name="main">
<meta>
<identification source="#organization_fi.finlex">
<FRBRWork><FRBRuri value="/akn/fi/act/statute-consolidated/2004/1224"/><FRBRalias name="eli"
value="http://data.finlex.fi/eli/sd/2004/1224/ajantasa"/><FRBRdate date="2004-12-21"
name="dateIssued"/><FRBRdate date="2004-12-28" name="datePublished"/><FRBRsubtype
value="statute-consolidated"/><FRBRnumber value="1224"/><FRBRauthoritative value="false"/></FRBRWork>
<FRBRExpression><FRBRuri value="/akn/fi/act/statute-consolidated/2004/1224/fin@20220503"/><FRBRalias name="eli"
value="http://data.finlex.fi/eli/sd/2004/1224/ajantasa/2022-06-22/fin"/><FRBRdate date="2004-12-21"
name="dateIssued"/><FRBRdate date="2026-07-09" name="dateConsolidated"/><FRBRversionNumber
value="20220503"/><FRBRlanguage language="fin"/></FRBRExpression>
</identification>
<references source="#organization_fi.finlex"><TLCOrganization eId="fi.ministry-of-social-affairs-and-health"
href="/akn/ontology/organization/fi.ministry-of-social-affairs-and-health" showAs="Sosiaali- ja
terveysministeriö"/><TLCConcept eId="act" href="/akn/ontology/concept/statute/type-statute.act"
showAs="Laki"/></references>
<proprietary
source="#organization_fi.finlex"><finlex:documentYear>2004</finlex:documentYear><finlex:administrativeBranch
refersTo="#fi.ministry-of-social-affairs-and-health"/><finlex:typeStatute refersTo="#act"/><finlex:isInForce
value="true"/>
<finlex:inForce><finlex:dateEntryIntoForce date="2005-01-01"/></finlex:inForce>
<finlex:amendedBy>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/2014/678">678/2014</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2015-01-01">1.1.2015</finlex:dateEntryIntoForce></finlex:inForce>
</finlex:statuteReference>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/2013/1197">1197/2013</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2014-01-01">1.1.2014</finlex:dateEntryIntoForce></finlex:inForce>
</finlex:statuteReference>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/2022/28">28/2022</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2022-08-01">1.8.2022</finlex:dateEntryIntoForce></finlex:inForce>
</finlex:statuteReference>
</finlex:amendedBy>
</proprietary>
</meta>
<preface><p><docNumber>1224/2004</docNumber><docTitle>Sairausvakuutuslaki</docTitle></p></preface>
<preamble>
<formula eId="enactingClause" name="enactingClause"><p>Eduskunnan päätöksen mukaisesti säädetään:</p></formula>
</preamble>
<body>
<hcontainer finlex:outline="Säädöksen teksti" name="statuteProvisionsWrapper">
<part eId="part_3"><num>III OSA</num><heading eId="part_3__heading">PÄIVÄRAHAETUUDET</heading>
<chapter eId="part_3__chp_8"><num>8 luku</num><heading eId="part_3__chp_8__headingv20060459"
finlex:originalVersion="@20060459" finlex:originalVersionLabel="8.6.2006/459"> Sairauspäiväraha ja
osasairauspäiväraha <ref href="#entryIntoForce_20060459">(8.6.2006/459)</ref></heading>
<section eId="part_3__chp_8__sec_1"><num>1 §</num><heading
eId="part_3__chp_8__sec_1__heading">Sairauspäiväraha</heading>
<subsection eId="part_3__chp_8__sec_1__subsec_1">
<content><p>Sairauspäivärahaa maksetaan työkyvyttömyyden aiheuttaman ansionmenetyksen
korvaamiseksi.</p></content>
</subsection>
</section>
</chapter>
<chapter eId="part_3__chp_9v20220028" finlex:originalVersion="@20220028"
finlex:originalVersionLabel="14.1.2022/28"><num>9 luku</num><heading
eId="part_3__chp_9v20220028__headingv20220028">Vanhempainpäivärahat</heading>
<section eId="part_3__chp_9v20220028__sec_1v20220028" finlex:originalVersion="@20220028"
finlex:originalVersionLabel="14.1.2022/28"><num>1 §</num><heading
eId="part_3__chp_9v20220028__sec_1v20220028__headingv20220028">Oikeus raskausrahaan</heading>
<subsection eId="part_3__chp_9v20220028__sec_1v20220028__subsec_1v20220028">
<content><p>Vakuutetulla, jonka raskaus on kestänyt vähintään 154 päivää, on oikeus saada
raskausrahaa.</p></content>
</subsection>
</section>
<hcontainer eId="note_23" finlex:outline="huomautus" name="noteAuthorial">
<content><p> L:lla <ref href="/akn/fi/act/statute/2022/28">28/2022</ref> muutettu 1 § tulee voimaan 1.8.2022.
</p></content>
</hcontainer>
</chapter>
<hcontainer eId="note_34" finlex:outline="huomautus" name="noteAuthorial">
<content><p> L:lla <ref href="/akn/fi/act/statute/2022/28">28/2022</ref> muutettu 9 luku tulee voimaan 1.8.2022.
Aiempi sanamuoto kuuluu: </p></content>
</hcontainer>
<chapter eId="part_3__chp_9"><num>9 luku</num><heading
eId="part_3__chp_9__heading">Vanhempainpäivärahat</heading>
<section eId="part_3__chp_9__sec_1"><num>1 §</num><heading eId="part_3__chp_9__sec_1__heading">Oikeus
vanhempainpäivärahaan</heading>
<subsection eId="part_3__chp_9__sec_1__subsec_1v20131197" finlex:originalVersion="@20131197"
finlex:originalVersionLabel="30.12.2013/1197">
<content><p>Vakuutetulla on oikeus vanhempainpäivärahaan edellyttäen, että hän on ollut tämän lain mukaisesti
vakuutettu Suomessa vähintään 180 päivää välittömästi ennen laskettua synnytysaikaa tai ennen 11 §:ssä
tarkoitetun lapsen sijoittamista vakuutetun luokse. Suomessa vakuutettuna olon aikaan rinnastetaan aika
vakuutettuna toisessa Euroopan unionin jäsenvaltiossa tai sellaisessa valtiossa, jossa sovelletaan unionin
lainsäädäntöä.</p></content>
</subsection>
</section>
<section eId="part_3__chp_9__sec_12v20140678" finlex:originalVersion="@20140678"
finlex:originalVersionLabel="22.8.2014/678"><num>12 §</num><heading
eId="part_3__chp_9__sec_12v20140678__headingv20140678">Adoptiovanhemman vanhempainrahakausi</heading>
<subsection eId="part_3__chp_9__sec_12v20140678__subsec_2v20140678">
<content><p>Jos adoptiovanhemman vanhempainrahakaudella alkaa oikeus uuteen äitiys- tai vanhempainrahaan taikka
adoptiovanhemman vanhempainrahaan, edellisen vanhempainrahan maksaminen päättyy uuden äitiys- tai
vanhempainrahakauden tai adoptiovanhemman vanhempainrahakauden alkaessa.</p></content>
</subsection>
</section>
</chapter>
</part>
</hcontainer>
</body>
</act>
</akomaNtoso>
""".encode()

# Laki työttömyysetuuksien rahoituksesta fin@20220891, the new chapter 4 a of 2023: 14 § had been
# repealed in 2016 and was enacted afresh. The wording before is printed with the same eId and «_2» added.
REENACTED_SECTION_PAYLOAD = """
<akomaNtoso xmlns="http://docs.oasis-open.org/legaldocml/ns/akn/3.0"
xmlns:finlex="http://data.finlex.fi/schema/finlex">
<act contains="multipleVersions" name="main">
<meta>
<identification source="#organization_fi.finlex">
<FRBRWork><FRBRuri value="/akn/fi/act/statute-consolidated/1998/555"/><FRBRalias name="eli"
value="http://data.finlex.fi/eli/sd/1998/555/ajantasa"/><FRBRdate date="1998-07-24" name="dateIssued"/><FRBRdate
date="1998-08-04" name="datePublished"/><FRBRsubtype value="statute-consolidated"/><FRBRnumber
value="555"/><FRBRauthoritative value="false"/></FRBRWork>
<FRBRExpression><FRBRuri value="/akn/fi/act/statute-consolidated/1998/555/fin@20220891"/><FRBRalias name="eli"
value="http://data.finlex.fi/eli/sd/1998/555/ajantasa/2022-11-11/fin"/><FRBRdate date="1998-07-24"
name="dateIssued"/><FRBRdate date="2026-01-16" name="dateConsolidated"/><FRBRversionNumber
value="20220891"/><FRBRlanguage language="fin"/></FRBRExpression>
</identification>
<references source="#organization_fi.finlex"><TLCOrganization eId="fi.ministry-of-social-affairs-and-health"
href="/akn/ontology/organization/fi.ministry-of-social-affairs-and-health" showAs="Sosiaali- ja
terveysministeriö"/><TLCConcept eId="act" href="/akn/ontology/concept/statute/type-statute.act"
showAs="Laki"/></references>
<proprietary
source="#organization_fi.finlex"><finlex:documentYear>1998</finlex:documentYear><finlex:administrativeBranch
refersTo="#fi.ministry-of-social-affairs-and-health"/><finlex:typeStatute refersTo="#act"/><finlex:isInForce
value="true"/>
<finlex:inForce><finlex:dateEntryIntoForce date="1998-09-01"/></finlex:inForce>
<finlex:amendedBy>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/2022/678">678/2022</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2023-01-01">1.1.2023</finlex:dateEntryIntoForce></finlex:inForce>
</finlex:statuteReference>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/2015/1653">1653/2015</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2016-01-01">1.1.2016</finlex:dateEntryIntoForce></finlex:inForce>
</finlex:statuteReference>
</finlex:amendedBy>
</proprietary>
</meta>
<preface><p><docNumber>555/1998</docNumber><docTitle>Laki työttömyysetuuksien
rahoituksesta</docTitle></p></preface>
<preamble>
<formula eId="enactingClause" name="enactingClause"><p>Eduskunnan päätöksen mukaisesti säädetään:</p></formula>
</preamble>
<body>
<hcontainer finlex:outline="Säädöksen teksti" name="statuteProvisionsWrapper">
<chapter eId="chp_4"><num>4 luku</num><heading eId="chp_4__headingv20151653" finlex:originalVersion="@20151653"
finlex:originalVersionLabel="30.12.2015/1653"> Työttömyysvakuutusmaksuvelvollisuus <ref
href="#entryIntoForce_20151653">(30.12.2015/1653)</ref></heading>
<section eId="chp_4__sec_12v20151653" finlex:originalVersion="@20151653"
finlex:originalVersionLabel="30.12.2015/1653"><num>12 §</num><heading
eId="chp_4__sec_12v20151653__headingv20151653">Työnantajan ja työntekijän vakuutusmaksuvelvollisuus</heading>
<subsection eId="chp_4__sec_12v20151653__subsec_1v20151653">
<content><p>Työnantajalla ja 15 §:ssä tarkoitetulla työntekijällä on velvollisuus maksaa työttömyysvakuutusmaksu
työntekijän Suomessa tekemästä työstä, jollei jäljempänä toisin säädetä.</p></content>
</subsection>
</section>
</chapter>
<chapter eId="chp_4av20220678" finlex:originalVersion="@20220678"
finlex:originalVersionLabel="8.7.2022/678"><num>4 a luku</num><heading
eId="chp_4av20220678__headingv20220678">Muutosturvamaksu</heading>
<section eId="chp_4av20220678__sec_14v20220678" finlex:originalVersion="@20220678"
finlex:originalVersionLabel="8.7.2022/678"><num>14 §</num><heading
eId="chp_4av20220678__sec_14v20220678__headingv20220678">Työnantajan muutosturvamaksu</heading>
<subsection eId="chp_4av20220678__sec_14v20220678__subsec_1v20220678">
<content><p>Työnantajan muutosturvamaksu muodostuu 14 a §:n mukaisesta irtisanovan työnantajan
muutosturvamaksusta ja 14 b §:n mukaisesta yhteisestä osasta.</p></content>
</subsection>
</section>
<hcontainer eId="note_4" finlex:outline="huomautus" name="noteAuthorial">
<content><p> L:lla <ref href="/akn/fi/act/statute/2022/678">678/2022</ref> lisätty 14 § tulee voimaan 1.1.2023.
Aiempi sanamuoto kuuluu: </p></content>
</hcontainer>
<section eId="chp_4av20220678__sec_14v20220678_2" finlex:originalVersion="@20220678"
finlex:originalVersionLabel="8.7.2022/678"><num>14 §</num>
<content><p> 14 § on kumottu L:lla <ref href="#entryIntoForce_20151653">30.12.2015/1653</ref>. </p></content>
</section>
</chapter>
<hcontainer eId="note_13" finlex:outline="huomautus" name="noteAuthorial">
<content><p> L:lla <ref href="/akn/fi/act/statute/2022/678">678/2022</ref> lisätty 4 a luku tulee voimaan
1.1.2023. </p></content>
</hcontainer>
</hcontainer>
</body>
</act>
</akomaNtoso>
""".encode()

# Työttömyysturvalaki fin@20240401, chapter 5: 4 § in the wording of statute 1300/2023 is served with
# the eId of 6 §.
MISKEYED_SECTION_PAYLOAD = """
<akomaNtoso xmlns="http://docs.oasis-open.org/legaldocml/ns/akn/3.0"
xmlns:finlex="http://data.finlex.fi/schema/finlex">
<act contains="multipleVersions" name="main">
<meta>
<identification source="#organization_fi.finlex">
<FRBRWork><FRBRuri value="/akn/fi/act/statute-consolidated/2002/1290"/><FRBRalias name="eli"
value="http://data.finlex.fi/eli/sd/2002/1290/ajantasa"/><FRBRdate date="2002-12-30"
name="dateIssued"/><FRBRdate date="2002-12-31" name="datePublished"/><FRBRsubtype
value="statute-consolidated"/><FRBRnumber value="1290"/><FRBRauthoritative value="false"/></FRBRWork>
<FRBRExpression><FRBRuri value="/akn/fi/act/statute-consolidated/2002/1290/fin@20240401"/><FRBRalias name="eli"
value="http://data.finlex.fi/eli/sd/2002/1290/ajantasa/2024-06-28/fin"/><FRBRdate date="2002-12-30"
name="dateIssued"/><FRBRdate date="2026-07-09" name="dateConsolidated"/><FRBRversionNumber
value="20240401"/><FRBRlanguage language="fin"/></FRBRExpression>
</identification>
<references source="#organization_fi.finlex"><TLCOrganization eId="fi.ministry-of-social-affairs-and-health"
href="/akn/ontology/organization/fi.ministry-of-social-affairs-and-health" showAs="Sosiaali- ja
terveysministeriö"/><TLCConcept eId="act" href="/akn/ontology/concept/statute/type-statute.act"
showAs="Laki"/></references>
<proprietary
source="#organization_fi.finlex"><finlex:documentYear>2002</finlex:documentYear><finlex:administrativeBranch
refersTo="#fi.ministry-of-social-affairs-and-health"/><finlex:typeStatute refersTo="#act"/><finlex:isInForce
value="true"/>
<finlex:inForce><finlex:dateEntryIntoForce date="2003-01-01"/></finlex:inForce>
<finlex:amendedBy>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/2023/1300">1300/2023</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2024-01-01">1.1.2024</finlex:dateEntryIntoForce></finlex:inForce>
</finlex:statuteReference>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/2019/1217">1217/2019</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2020-01-01">1.1.2020</finlex:dateEntryIntoForce></finlex:inForce>
</finlex:statuteReference>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/2013/1049">1049/2013</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2014-01-01">1.1.2014</finlex:dateEntryIntoForce></finlex:inForce>
</finlex:statuteReference>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/2009/1188">1188/2009</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2010-01-01">1.1.2010</finlex:dateEntryIntoForce></finlex:inForce>
</finlex:statuteReference>
</finlex:amendedBy>
</proprietary>
</meta>
<preface><p><docNumber>1290/2002</docNumber><docTitle>Työttömyysturvalaki</docTitle></p></preface>
<preamble>
<formula eId="enactingClause" name="enactingClause"><p>Eduskunnan päätöksen mukaisesti säädetään:</p></formula>
</preamble>
<body>
<hcontainer finlex:outline="Säädöksen teksti" name="statuteProvisionsWrapper">
<part eId="part_2"><num>II OSA</num><heading eId="part_2__heading">TYÖTTÖMYYSPÄIVÄRAHA</heading>
<chapter eId="part_2__chp_5"><num>5 luku</num><heading eId="part_2__chp_5__heading">Työttömyyspäivärahan
saamisen edellytykset</heading>
<section eId="part_2__chp_5__sec_1"><num>1 §</num><heading
eId="part_2__chp_5__sec_1__heading">Työttömyyspäivärahaetuudet</heading>
<subsection eId="part_2__chp_5__sec_1__subsec_1">
<content><p>Työttömyyspäiväraha myönnetään joko ansiopäivärahana tai peruspäivärahana.</p></content>
</subsection>
</section>
<section eId="part_2__chp_5__sec_6v20231300" finlex:originalVersion="@20231300"
finlex:originalVersionLabel="28.12.2023/1300"><num>4 §</num><heading
eId="part_2__chp_5__sec_6v20231300__headingv20231300">Palkansaajan työssäoloehdon kertyminen</heading>
<subsection eId="part_2__chp_5__sec_6v20231300__subsec_1v20231300">
<content><p> Työssäoloehtokuukaudeksi luetaan sellainen kalenterikuukausi, jona henkilölle on maksettu
vakuutuksenalaista vakiintunutta palkkaa vähintään 930 euroa. Työssäoloehtokuukaudeksi luetaan myös sellaiset
kaksi erillistä kalenterikuukautta (<i>puolikas työssäoloehtokuukausi</i>), joiden kummankin aikana maksettu
vakuutuksenalainen vakiintunut palkka on alle 930 euroa mutta vähintään 465 euroa. </p></content>
</subsection>
</section>
<section eId="part_2__chp_5__sec_6v20131049" finlex:originalVersion="@20131049"
finlex:originalVersionLabel="20.12.2013/1049"><num>6 §</num><heading
eId="part_2__chp_5__sec_6v20131049__headingv20131049">Yrittäjän oikeus työttömyyspäivärahaan</heading>
<subsection eId="part_2__chp_5__sec_6v20131049__subsec_2v20131049">
<content><p>Peruspäivärahaan on oikeus yrittäjällä, joka on täyttänyt yrittäjän työssäoloehdon.</p></content>
</subsection>
</section>
</chapter>
<chapter eId="part_2__chp_6"><num>6 luku</num><heading eId="part_2__chp_6__heading">Työttömyyspäivärahan määrä
ja kesto</heading>
<section eId="part_2__chp_6__sec_1v20091188" finlex:originalVersion="@20091188"
finlex:originalVersionLabel="22.12.2009/1188"><num>1 §</num><heading
eId="part_2__chp_6__sec_1v20091188__headingv20091188">Työttömyyspäivärahan määrä</heading>
<subsection eId="part_2__chp_6__sec_1v20091188__subsec_1v20191217" finlex:originalVersion="@20191217"
finlex:originalVersionLabel="4.12.2019/1217">
<content><p>Peruspäiväraha on 33,33 euroa päivältä.</p></content>
</subsection>
<subsection eId="part_2__chp_6__sec_1v20091188__subsec_2v20191217" finlex:originalVersion="@20191217"
finlex:originalVersionLabel="4.12.2019/1217">
<content><p>Peruspäivärahan korotusosa on 4,74 euroa päivältä.</p></content>
</subsection>
</section>
</chapter>
</part>
</hcontainer>
</body>
</act>
</akomaNtoso>
""".encode()

# Työttömyysturvalaki fin@20211015: 13 luku 1 § is printed «1§».
NUMBER_TYPO_PAYLOAD = """
<akomaNtoso xmlns="http://docs.oasis-open.org/legaldocml/ns/akn/3.0"
xmlns:finlex="http://data.finlex.fi/schema/finlex">
<act contains="multipleVersions" name="main">
<meta>
<identification source="#organization_fi.finlex">
<FRBRWork><FRBRuri value="/akn/fi/act/statute-consolidated/2002/1290"/><FRBRalias name="eli"
value="http://data.finlex.fi/eli/sd/2002/1290/ajantasa"/><FRBRdate date="2002-12-30"
name="dateIssued"/><FRBRdate date="2002-12-31" name="datePublished"/><FRBRsubtype
value="statute-consolidated"/><FRBRnumber value="1290"/><FRBRauthoritative value="false"/></FRBRWork>
<FRBRExpression><FRBRuri value="/akn/fi/act/statute-consolidated/2002/1290/fin@20211015"/><FRBRalias name="eli"
value="http://data.finlex.fi/eli/sd/2002/1290/ajantasa/2021-11-19/fin"/><FRBRdate date="2002-12-30"
name="dateIssued"/><FRBRdate date="2026-07-09" name="dateConsolidated"/><FRBRversionNumber
value="20211015"/><FRBRlanguage language="fin"/></FRBRExpression>
</identification>
<references source="#organization_fi.finlex"><TLCOrganization eId="fi.ministry-of-social-affairs-and-health"
href="/akn/ontology/organization/fi.ministry-of-social-affairs-and-health" showAs="Sosiaali- ja
terveysministeriö"/><TLCConcept eId="act" href="/akn/ontology/concept/statute/type-statute.act"
showAs="Laki"/></references>
<proprietary
source="#organization_fi.finlex"><finlex:documentYear>2002</finlex:documentYear><finlex:administrativeBranch
refersTo="#fi.ministry-of-social-affairs-and-health"/><finlex:typeStatute refersTo="#act"/><finlex:isInForce
value="true"/>
<finlex:inForce><finlex:dateEntryIntoForce date="2003-01-01"/></finlex:inForce>
<finlex:amendedBy>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute/2020/254">254/2020</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2020-04-20">20.4.2020</finlex:dateEntryIntoForce></finlex:inForce>
</finlex:statuteReference>
</finlex:amendedBy>
</proprietary>
</meta>
<preface><p><docNumber>1290/2002</docNumber><docTitle>Työttömyysturvalaki</docTitle></p></preface>
<preamble>
<formula eId="enactingClause" name="enactingClause"><p>Eduskunnan päätöksen mukaisesti säädetään:</p></formula>
</preamble>
<body>
<hcontainer finlex:outline="Säädöksen teksti" name="statuteProvisionsWrapper">
<part eId="part_2"><num>II OSA</num><heading eId="part_2__heading">TYÖTTÖMYYSPÄIVÄRAHA</heading>
<chapter eId="part_2__chp_5"><num>5 luku</num><heading eId="part_2__chp_5__heading">Työttömyyspäivärahan
saamisen edellytykset</heading>
<section eId="part_2__chp_5__sec_1"><num>1 §</num><heading
eId="part_2__chp_5__sec_1__heading">Työttömyyspäivärahaetuudet</heading>
<subsection eId="part_2__chp_5__sec_1__subsec_1">
<content><p>Työttömyyspäiväraha myönnetään joko ansiopäivärahana tai peruspäivärahana.</p></content>
</subsection>
</section>
</chapter>
</part>
<part eId="part_6"><num>VI OSA</num><heading eId="part_6__heading">ERINÄISET SÄÄNNÖKSET</heading>
<chapter eId="part_6__chp_13"><num>13 luku</num><heading eId="part_6__chp_13__heading">Tietojen saamista ja
luovuttamista koskevat säännökset</heading>
<section eId="part_6__chp_13__sec_1"><num>1§</num><heading eId="part_6__chp_13__sec_1__heading">Oikeus tietojen
saamiseen</heading>
<subsection eId="part_6__chp_13__sec_1__subsec_3v20200254" finlex:originalVersion="@20200254"
finlex:originalVersionLabel="17.4.2020/254">
<content><p>Kansaneläkelaitoksen on ilmoitettava asianomaiselle työttömyyskassalle tämän tai muun lain mukaisen
etuuden ratkaisemista varten, jos ansioon suhteutetun päivärahan saajalle tai tämän puolisolle myönnetään lasten
kotihoidon ja yksityisen hoidon tuesta annetun lain mukainen kotihoidon tuki.</p></content>
</subsection>
</section>
</chapter>
</part>
</hcontainer>
</body>
</act>
</akomaNtoso>
""".encode()

# The yearly state income tax scale: an act of its own, never amended, so the consolidated collection
# holds it with no version at all (fin@).
SCALE_2025_PAYLOAD = """
<akomaNtoso xmlns="http://docs.oasis-open.org/legaldocml/ns/akn/3.0"
xmlns:finlex="http://data.finlex.fi/schema/finlex">
<act contains="multipleVersions" name="main">
<meta>
<identification source="#organization_fi.finlex">
<FRBRWork><FRBRuri value="/akn/fi/act/statute-consolidated/2024/701"/><FRBRalias name="eli"
value="http://data.finlex.fi/eli/sd/2024/701/ajantasa"/><FRBRdate date="2024-12-05" name="dateIssued"/><FRBRdate
date="2024-12-10" name="datePublished"/><FRBRsubtype value="statute-consolidated"/><FRBRnumber
value="701"/><FRBRauthoritative value="false"/></FRBRWork>
<FRBRExpression><FRBRuri value="/akn/fi/act/statute-consolidated/2024/701/fin@"/><FRBRalias name="eli"
value="http://data.finlex.fi/eli/sd/2024/701/ajantasa/2024-12-05/fin"/><FRBRdate date="2024-12-05"
name="dateIssued"/><FRBRdate date="2024-12-05" name="dateConsolidated"/><FRBRversionNumber
value="20240701"/><FRBRlanguage language="fin"/></FRBRExpression>
</identification>
<references source="#organization_fi.finlex"><TLCOrganization eId="fi.ministry-of-finance"
href="/akn/ontology/organization/fi.ministry-of-finance" showAs="Valtiovarainministeriö"/><TLCConcept eId="act"
href="/akn/ontology/concept/statute/type-statute.act" showAs="Laki"/></references>
<proprietary
source="#organization_fi.finlex"><finlex:documentYear>2024</finlex:documentYear><finlex:administrativeBranch
refersTo="#fi.ministry-of-finance"/><finlex:typeStatute refersTo="#act"/><finlex:isInForce value="true"/>
<finlex:inForce><finlex:dateEntryIntoForce date="2025-01-01"/></finlex:inForce>
</proprietary>
</meta>
<preface><p><docNumber>701/2024</docNumber><docTitle>Laki vuoden 2025
tuloveroasteikosta</docTitle></p></preface>
<preamble>
<formula eId="enactingClause" name="enactingClause"><p>Eduskunnan päätöksen mukaisesti säädetään:</p></formula>
</preamble>
<body>
<hcontainer finlex:outline="Säädöksen teksti" name="statuteProvisionsWrapper">
<section eId="sec_1"><num>1 §</num>
<subsection eId="sec_1__subsec_1">
<content><p> Vuodelta 2025 toimitettavassa verotuksessa määrätään tuloverolain <ref
href="/akn/fi/act/statute-consolidated/1992/1535">(1535/1992)</ref> perusteella valtiolle ansiotulosta
suoritettava tulovero progressiivisen tuloveroasteikon mukaan seuraavasti: </p>
<table>
<tr><td class="align-left colsep-0 rowsep-0 valign-top width-33"><p>Verotettava ansiotulo, euroa</p></td><td
class="align-left colsep-0 rowsep-0 valign-top width-33"><p>Vero alarajan kohdalla, euroa</p></td><td
class="align-left colsep-0 rowsep-0 valign-top width-33"><p>Vero alarajan ylittävästä tulon osasta,
%</p></td></tr>
<tr><td class="align-left colsep-0 rowsep-0 valign-top width-33"><p>0</p></td><td class="align-left colsep-0
rowsep-0 valign-top width-33"><p>0</p></td><td class="align-left colsep-0 rowsep-0 valign-top
width-33"><p>12,64</p></td></tr>
<tr><td class="align-left colsep-0 rowsep-0 valign-top width-33"><p>21 200</p></td><td class="align-left
colsep-0 rowsep-0 valign-top width-33"><p> 2 679,68</p></td><td class="align-left colsep-0 rowsep-0 valign-top
width-33"><p>19</p></td></tr>
<tr><td class="align-left colsep-0 rowsep-0 valign-top width-33"><p>31 500</p></td><td class="align-left
colsep-0 rowsep-0 valign-top width-33"><p> 4 636,68</p></td><td class="align-left colsep-0 rowsep-0 valign-top
width-33"><p>30,25</p></td></tr>
<tr><td class="align-left colsep-0 rowsep-0 valign-top width-33"><p>52 100</p></td><td class="align-left
colsep-0 rowsep-0 valign-top width-33"><p>10 868,18</p></td><td class="align-left colsep-0 rowsep-0 valign-top
width-33"><p>34</p></td></tr>
<tr><td class="align-left colsep-0 rowsep-0 valign-top width-33"><p>88 200</p></td><td class="align-left
colsep-0 rowsep-0 valign-top width-33"><p>23 142,18</p></td><td class="align-left colsep-0 rowsep-0 valign-top
width-33"><p>41,75</p></td></tr>
<tr><td class="align-left colsep-0 rowsep-0 valign-top width-33"><p>150 000</p></td><td class="align-left
colsep-0 rowsep-0 valign-top width-33"><p>48 943,68</p></td><td class="align-left colsep-0 rowsep-0 valign-top
width-33"><p>44,25</p></td></tr>
</table>
</content>
</subsection>
</section>
<section eId="sec_2" finlex:entryIntoForce="true" finlex:vsId="701/2024"><num>2 §</num>
<subsection eId="sec_2__subsec_1">
<content><p>Tämä laki tulee voimaan 1 päivänä tammikuuta 2025.</p></content>
</subsection>
</section>
</hcontainer>
</body>
</act>
</akomaNtoso>
""".encode()

# The first «Laki vuoden 2023 tuloveroasteikosta»: enacted in June 2021 with the health and social
# services reform, repealed by 1122/2022 on the day it was to take effect. Finlex gives it no entry into
# force, only its repeal.
SCALE_2023_NEVER_IN_FORCE = """
<akomaNtoso xmlns="http://docs.oasis-open.org/legaldocml/ns/akn/3.0"
xmlns:finlex="http://data.finlex.fi/schema/finlex">
<act contains="multipleVersions" name="main">
<meta>
<identification source="#organization_fi.finlex">
<FRBRWork><FRBRuri value="/akn/fi/act/statute-consolidated/2021/620"/><FRBRalias name="eli"
value="http://data.finlex.fi/eli/sd/2021/620/ajantasa"/><FRBRdate date="2021-06-29" name="dateIssued"/><FRBRdate
date="2021-06-30" name="datePublished"/><FRBRsubtype value="statute-consolidated"/><FRBRnumber
value="620"/><FRBRauthoritative value="false"/></FRBRWork>
<FRBRExpression><FRBRuri value="/akn/fi/act/statute-consolidated/2021/620/fin@"/><FRBRalias name="eli"
value="http://data.finlex.fi/eli/sd/2021/620/ajantasa/2021-06-29/fin"/><FRBRdate date="2021-06-29"
name="dateIssued"/><FRBRdate date="2021-06-29" name="dateConsolidated"/><FRBRversionNumber
value="20210620"/><FRBRlanguage language="fin"/></FRBRExpression>
</identification>
<references source="#organization_fi.finlex"><TLCOrganization eId="fi.ministry-of-finance"
href="/akn/ontology/organization/fi.ministry-of-finance" showAs="Valtiovarainministeriö"/><TLCConcept eId="act"
href="/akn/ontology/concept/statute/type-statute.act" showAs="Laki"/></references>
<proprietary
source="#organization_fi.finlex"><finlex:documentYear>2021</finlex:documentYear><finlex:administrativeBranch
refersTo="#fi.ministry-of-finance"/><finlex:typeStatute refersTo="#act"/><finlex:isInForce value="false"/>
<finlex:repealedBy>
<finlex:statuteReference><finlex:ref href="/akn/fi/act/statute-consolidated/2022/1122">1122/2022</finlex:ref>
<finlex:inForce><finlex:dateEntryIntoForce
date="2023-01-01">1.1.2023</finlex:dateEntryIntoForce></finlex:inForce>
</finlex:statuteReference>
</finlex:repealedBy>
</proprietary>
</meta>
<preface><p><docNumber>620/2021</docNumber><docTitle>Laki vuoden 2023 tuloveroasteikosta</docTitle></p><block
eId="note_1" finlex:outline="huomautus" name="noteAuthorial"> Tämä laki on kumottu L:lla <ref
href="/akn/fi/act/statute-consolidated/2022/1122">20.12.2022/1122</ref>, joka on voimassa 1.1.2023 alkaen.
</block></preface>
<preamble>
<formula eId="enactingClause" name="enactingClause"><p>Eduskunnan päätöksen mukaisesti säädetään:</p></formula>
</preamble>
<body>
<hcontainer finlex:outline="Säädöksen teksti" name="statuteProvisionsWrapper">
<section eId="sec_1"><num>1 §</num>
<subsection eId="sec_1__subsec_1">
<content><p> Vuodelta 2023 toimitettavassa verotuksessa määrätään tuloverolain <ref
href="/akn/fi/act/statute-consolidated/1992/1535">(1535/1992)</ref> perusteella valtiolle ansiotulosta
suoritettava tulovero progressiivisen tuloveroasteikon mukaan seuraavasti: </p>
<table>
<tr><td class="align-left colsep-1 rowsep-1 valign-top width-33"><p><b>Verotettava ansiotulo,
euroa</b></p></td><td class="align-left colsep-1 rowsep-1 valign-top width-33"><p><b>Vero alarajan kohdalla,
euroa</b></p></td><td class="align-left colsep-0 rowsep-1 valign-top width-33"><p><b>Vero alarajan ylittävästä
tulon osasta, %</b></p></td></tr>
<tr><td class="align-left colsep-1 rowsep-1 valign-top width-33"><p>0–18 100</p></td><td class="align-left
colsep-1 rowsep-1 valign-top width-33"><p>0</p></td><td class="align-left colsep-0 rowsep-1 valign-top
width-33"><p>13,26</p></td></tr>
<tr><td class="align-left colsep-1 rowsep-1 valign-top width-33"><p>18 100–27 200</p></td><td class="align-left
colsep-1 rowsep-1 valign-top width-33"><p>2 400,06</p></td><td class="align-left colsep-0 rowsep-1 valign-top
width-33"><p>19,00</p></td></tr>
<tr><td class="align-left colsep-1 rowsep-1 valign-top width-33"><p>27 200–44 800</p></td><td class="align-left
colsep-1 rowsep-1 valign-top width-33"><p>4 129,06</p></td><td class="align-left colsep-0 rowsep-1 valign-top
width-33"><p>30,75</p></td></tr>
<tr><td class="align-left colsep-1 rowsep-1 valign-top width-33"><p>44 800–78 500</p></td><td class="align-left
colsep-1 rowsep-1 valign-top width-33"><p>9 541,06</p></td><td class="align-left colsep-0 rowsep-1 valign-top
width-33"><p>34,50</p></td></tr>
<tr><td class="align-left colsep-1 rowsep-0 valign-top width-33"><p>78 500–</p></td><td class="align-left
colsep-1 rowsep-0 valign-top width-33"><p>21 167,56</p></td><td class="align-left colsep-0 rowsep-0 valign-top
width-33"><p>44,50</p></td></tr>
</table>
</content>
</subsection>
</section>
</hcontainer>
<hcontainer name="entryIntoForceStart"/>
<hcontainer name="entryIntoForceStart"/>
<hcontainer eId="entryIntoForce" name="entryIntoForce"><heading>Voimaantulo ja soveltaminen</heading>
<content><p finlex:vsId="620/2021">Tämä laki tulee voimaan 1 päivänä tammikuuta 2023.</p></content>
</hcontainer>
</body>
</act>
</akomaNtoso>
""".encode()

# A yearly ministerial decree: the employee's earnings-related pension contribution rates for 2025.
# Decrees are in the same collection as acts.
DECREE_PAYLOAD = """
<akomaNtoso xmlns="http://docs.oasis-open.org/legaldocml/ns/akn/3.0"
xmlns:finlex="http://data.finlex.fi/schema/finlex">
<act contains="multipleVersions" name="main">
<meta>
<identification source="#organization_fi.finlex">
<FRBRWork><FRBRuri value="/akn/fi/act/statute-consolidated/2024/621"/><FRBRalias name="eli"
value="http://data.finlex.fi/eli/sd/2024/621/ajantasa"/><FRBRdate date="2024-11-08" name="dateIssued"/><FRBRdate
date="2024-11-13" name="datePublished"/><FRBRsubtype value="statute-consolidated"/><FRBRnumber
value="621"/><FRBRauthoritative value="false"/></FRBRWork>
<FRBRExpression><FRBRuri value="/akn/fi/act/statute-consolidated/2024/621/fin@"/><FRBRalias name="eli"
value="http://data.finlex.fi/eli/sd/2024/621/ajantasa/2024-11-08/fin"/><FRBRdate date="2024-11-08"
name="dateIssued"/><FRBRdate date="2024-11-08" name="dateConsolidated"/><FRBRversionNumber
value="20240621"/><FRBRlanguage language="fin"/></FRBRExpression>
</identification>
<references source="#organization_fi.finlex"><TLCOrganization eId="fi.ministry-of-social-affairs-and-health"
href="/akn/ontology/organization/fi.ministry-of-social-affairs-and-health" showAs="Sosiaali- ja
terveysministeriö"/><TLCConcept eId="decree" href="/akn/ontology/concept/statute/type-statute.decree"
showAs="Asetus"/></references>
<proprietary
source="#organization_fi.finlex"><finlex:documentYear>2024</finlex:documentYear><finlex:administrativeBranch
refersTo="#fi.ministry-of-social-affairs-and-health"/><finlex:typeStatute refersTo="#decree"/><finlex:isInForce
value="true"/>
<finlex:inForce><finlex:dateEntryIntoForce date="2025-01-01"/></finlex:inForce>
</proprietary>
</meta>
<preface><p><docNumber>621/2024</docNumber><docTitle>Sosiaali- ja terveysministeriön asetus työntekijän
työeläkevakuutusmaksuprosenteista vuonna 2025</docTitle></p></preface>
<preamble>
<formula eId="enactingClause" name="enactingClause"><p> Sosiaali- ja terveysministeriön päätöksen mukaisesti
säädetään työntekijän eläkelain <ref href="/akn/fi/act/statute-consolidated/2006/395#sec_153">(395/2006) 153
§:n</ref> 2 momentin ja työntekijän eläkelain muuttamisesta annetun lain voimaanpanolain <ref
href="/akn/fi/act/statute-consolidated/2016/71#sec_4">(71/2016) 4 §:n</ref> 3 momentin nojalla, sellaisena kuin
niistä on työntekijän eläkelain 153 § 2 momentti laissa 945/2016: </p></formula>
</preamble>
<body>
<hcontainer finlex:outline="Säädöksen teksti" name="statuteProvisionsWrapper">
<section eId="sec_1"><num>1 §</num>
<subsection eId="sec_1__subsec_1">
<content><p> Työntekijän eläkelain <ref href="/akn/fi/act/statute-consolidated/2006/395#sec_153">(395/2006) 153
§:n</ref> 1 momentissa tarkoitettu työntekijän työeläkevakuutusmaksuprosentti on 7,15 ja työntekijän eläkelain
muuttamisesta annetun lain voimaanpanolain <ref href="/akn/fi/act/statute-consolidated/2016/71#sec_4">(71/2016)
4 §:n</ref> 3 momentissa tarkoitettu korotettu työeläkevakuutusmaksuprosentti on 8,65 vuonna 2025.
</p></content>
</subsection>
</section>
<section eId="sec_2" finlex:entryIntoForce="true" finlex:vsId="621/2024"><num>2 §</num>
<subsection eId="sec_2__subsec_1">
<content><p>Tämä asetus tulee voimaan 1 päivänä tammikuuta 2025.</p></content>
</subsection>
</section>
</hcontainer>
</body>
</act>
</akomaNtoso>
""".encode()

# A yearly act that is temporary: Finlex gives its last day in force.
RATES_2025_PAYLOAD = """
<akomaNtoso xmlns="http://docs.oasis-open.org/legaldocml/ns/akn/3.0"
xmlns:finlex="http://data.finlex.fi/schema/finlex">
<act contains="multipleVersions" name="main">
<meta>
<identification source="#organization_fi.finlex">
<FRBRWork><FRBRuri value="/akn/fi/act/statute-consolidated/2024/694"/><FRBRalias name="eli"
value="http://data.finlex.fi/eli/sd/2024/694/ajantasa"/><FRBRdate date="2024-12-05" name="dateIssued"/><FRBRdate
date="2024-12-09" name="datePublished"/><FRBRsubtype value="statute-consolidated"/><FRBRnumber
value="694"/><FRBRauthoritative value="false"/></FRBRWork>
<FRBRExpression><FRBRuri value="/akn/fi/act/statute-consolidated/2024/694/fin@"/><FRBRalias name="eli"
value="http://data.finlex.fi/eli/sd/2024/694/ajantasa/2024-12-05/fin"/><FRBRdate date="2024-12-05"
name="dateIssued"/><FRBRdate date="2024-12-05" name="dateConsolidated"/><FRBRversionNumber
value="20240694"/><FRBRlanguage language="fin"/></FRBRExpression>
</identification>
<references source="#organization_fi.finlex"><TLCOrganization eId="fi.ministry-of-social-affairs-and-health"
href="/akn/ontology/organization/fi.ministry-of-social-affairs-and-health" showAs="Sosiaali- ja
terveysministeriö"/><TLCConcept eId="act" href="/akn/ontology/concept/statute/type-statute.act"
showAs="Laki"/></references>
<proprietary
source="#organization_fi.finlex"><finlex:documentYear>2024</finlex:documentYear><finlex:administrativeBranch
refersTo="#fi.ministry-of-social-affairs-and-health"/><finlex:typeStatute refersTo="#act"/><finlex:isInForce
value="false"/>
<finlex:inForce><finlex:dateEntryIntoForce date="2024-12-09"/><finlex:dateInForceEnd
date="2025-12-31"/></finlex:inForce>
</proprietary>
</meta>
<preface><p><docNumber>694/2024</docNumber><docTitle>Laki sairausvakuutusmaksujen maksuprosenteista vuonna
2025</docTitle></p></preface>
<preamble>
<formula eId="enactingClause" name="enactingClause"><p>Eduskunnan päätöksen mukaisesti säädetään: </p></formula>
</preamble>
<body>
<hcontainer finlex:outline="Säädöksen teksti" name="statuteProvisionsWrapper">
<section eId="sec_3"><num>3 §</num><heading eId="sec_3__heading">Työnantajan sairausvakuutusmaksun
maksuprosentti</heading>
<subsection eId="sec_3__subsec_1">
<content><p> Työnantajan vuonna 2025 maksama työnantajan sairausvakuutusmaksu on 1,87 prosenttia työnantajan
sairausvakuutusmaksusta annetun lain <ref href="/akn/fi/act/statute-consolidated/2016/771#sec_5">(771/2016) 5
§:ssä</ref> tarkoitetusta palkasta. </p></content>
</subsection>
</section>
</hcontainer>
</body>
</act>
</akomaNtoso>
""".encode()

# The 2021 Government decree on the 2022 health insurance contribution rates: the consolidated
# collection lists it with its dates and no text at all…
EMPTY_RECORD_PAYLOAD = """
<akomaNtoso xmlns="http://docs.oasis-open.org/legaldocml/ns/akn/3.0"
xmlns:finlex="http://data.finlex.fi/schema/finlex">
<act contains="multipleVersions" name="main">
<meta>
<identification source="#organization_fi.finlex">
<FRBRWork><FRBRuri value="/akn/fi/act/statute-consolidated/2021/1016"/><FRBRalias name="eli"
value="http://data.finlex.fi/eli/sd/2021/1016/ajantasa"/><FRBRdate date="2021-11-18"
name="dateIssued"/><FRBRdate date="2021-11-25" name="datePublished"/><FRBRsubtype
value="statute-consolidated"/><FRBRnumber value="1016"/><FRBRauthoritative value="false"/></FRBRWork>
<FRBRExpression><FRBRuri value="/akn/fi/act/statute-consolidated/2021/1016/fin@"/><FRBRalias name="eli"
value="http://data.finlex.fi/eli/sd/2021/1016/ajantasa/2021-11-18/fin"/><FRBRdate date="2021-11-18"
name="dateIssued"/><FRBRdate date="2021-11-18" name="dateConsolidated"/><FRBRversionNumber
value="20211016"/><FRBRlanguage language="fin"/></FRBRExpression>
</identification>
<references source="#organization_fi.finlex"><TLCOrganization eId="fi.ministry-of-social-affairs-and-health"
href="/akn/ontology/organization/fi.ministry-of-social-affairs-and-health" showAs="Sosiaali- ja
terveysministeriö"/><TLCConcept eId="decree" href="/akn/ontology/concept/statute/type-statute.decree"
showAs="Asetus"/></references>
<proprietary
source="#organization_fi.finlex"><finlex:documentYear>2021</finlex:documentYear><finlex:administrativeBranch
refersTo="#fi.ministry-of-social-affairs-and-health"/><finlex:typeStatute refersTo="#decree"/><finlex:isInForce
value="false"/>
<finlex:inForce><finlex:dateEntryIntoForce date="2022-01-01"/><finlex:dateInForceEnd
date="2022-12-31"/></finlex:inForce>
</proprietary>
</meta>
<preface><p><docNumber>1016/2021</docNumber><docTitle>Valtioneuvoston asetus sairausvakuutusmaksujen
maksuprosenteista vuonna 2022</docTitle></p></preface>
<body>
<hcontainer name="contentAbsent"/></body>
</act>
</akomaNtoso>
""".encode()

# … and the as-enacted collection holds the text, with no dates in its metadata.
ENACTED_DECREE_PAYLOAD = """
<akomaNtoso xmlns="http://docs.oasis-open.org/legaldocml/ns/akn/3.0"
xmlns:finlex="http://data.finlex.fi/schema/finlex">
<act contains="originalVersion" name="main">
<meta>
<identification source="#organization_fi.finlex">
<FRBRWork><FRBRuri value="/akn/fi/act/statute/2021/1016"/><FRBRalias name="eli"
value="http://data.finlex.fi/eli/sd/2021/1016/alkup"/><FRBRdate date="2021-11-18" name="dateIssued"/><FRBRdate
date="2021-11-25" name="datePublished"/><FRBRsubtype value="statute"/><FRBRnumber
value="1016"/><FRBRauthoritative value="true"/></FRBRWork>
<FRBRExpression><FRBRuri value="/akn/fi/act/statute/2021/1016/fin@"/><FRBRalias name="eli"
value="http://data.finlex.fi/eli/sd/2021/1016/alkup/fin"/><FRBRdate date="2021-11-18"
name="dateIssued"/><FRBRdate date="2021-11-25" name="datePublished"/><FRBRlanguage
language="fin"/></FRBRExpression>
</identification>
<references source="#organization_fi.finlex"><TLCConcept eId="decree"
href="/akn/ontology/concept/statute/type-statute.decree" showAs="Asetus"/><TLCConcept eId="new-statute"
href="/akn/ontology/concept/statute/category-statute.new-statute" showAs="Uusi säädös"/></references>
<proprietary source="#organization_fi.finlex"><finlex:typeStatute refersTo="#decree"/><finlex:categoryStatute
refersTo="#new-statute"/><finlex:documentYear>2021</finlex:documentYear></proprietary>
</meta>
<preface><p><docNumber>1016/2021</docNumber><docTitle>Valtioneuvoston asetus sairausvakuutusmaksujen
maksuprosenteista vuonna 2022</docTitle></p></preface>
<preamble>
<formula name="enactingClause"><p>Valtioneuvoston päätöksen mukaisesti säädetään sairausvakuutuslain (1224/2004)
18 luvun 23 §:n 2 momentin ja 24 §:n 4 momentin nojalla, sellaisina kuin ne ovat, ensin mainittu laissa 535/2019
ja viimeksi mainittu laissa 700/2010:</p></formula>
</preamble>
<body>
<hcontainer finlex:outline="Säädöksen teksti" name="statuteProvisionsWrapper">
<section eId="sec_3"><num>3 §</num><heading>Työnantajan sairausvakuutusmaksun maksuprosentti</heading>
<subsection eId="sec_3__subsec_1">
<content><p>Työnantajan vuonna 2022 maksama työnantajan sairausvakuutusmaksu on 1,34 prosenttia työnantajan
sairausvakuutusmaksusta annetun lain (771/2016) 5 §:ssä tarkoitetusta palkasta.</p></content>
</subsection>
</section>
<section eId="sec_4"><num>4 §</num><heading>Voimaantulo</heading>
<subsection eId="sec_4__subsec_1">
<content><p>Tämä asetus tulee voimaan 1 päivänä tammikuuta 2022 ja on voimassa 31 päivään joulukuuta
2022.</p></content>
</subsection>
<subsection eId="sec_4__subsec_2">
<content><p>Tämän asetuksen 1 §:ää sovelletaan vuodelta 2022 perittävään sairausvakuutuksen
sairaanhoitomaksuun.</p></content>
</subsection>
<subsection eId="sec_4__subsec_3">
<content><p>Tämän asetuksen 2 ja 3 §:ää sovelletaan maksuihin, jotka perustuvat vuonna 2022 maksettavaan
palkkaan tai vahvistettuun yrittäjän työtuloon.</p></content>
</subsection>
</section>
</hcontainer>
</body>
</act>
</akomaNtoso>
""".encode()

# An amending statute as enacted: no consolidated text exists for it. It has no eIds, marks what it
# leaves out of the amended act, and states its commencement after the sections, where two provisions
# get dates of their own.
AMENDING_PAYLOAD = """
<akomaNtoso xmlns="http://docs.oasis-open.org/legaldocml/ns/akn/3.0"
xmlns:finlex="http://data.finlex.fi/schema/finlex">
<act contains="originalVersion" name="main">
<meta>
<identification source="#organization_fi.finlex">
<FRBRWork><FRBRuri value="/akn/fi/act/statute/2024/702"/><FRBRalias name="eli"
value="http://data.finlex.fi/eli/sd/2024/702/alkup"/><FRBRdate date="2024-12-05" name="dateIssued"/><FRBRdate
date="2024-12-10" name="datePublished"/><FRBRsubtype value="statute"/><FRBRnumber
value="702"/><FRBRauthoritative value="true"/></FRBRWork>
<FRBRExpression><FRBRuri value="/akn/fi/act/statute/2024/702/fin@"/><FRBRalias name="eli"
value="http://data.finlex.fi/eli/sd/2024/702/alkup/fin"/><FRBRdate date="2024-12-05"
name="dateIssued"/><FRBRdate date="2024-12-10" name="datePublished"/><FRBRlanguage
language="fin"/></FRBRExpression>
</identification>
<references source="#organization_fi.finlex"><TLCConcept eId="act"
href="/akn/ontology/concept/statute/type-statute.act" showAs="Laki"/><TLCConcept eId="amending-statute"
href="/akn/ontology/concept/statute/category-statute.amending-statute" showAs="Muutossäädös"/></references>
<proprietary source="#organization_fi.finlex"><finlex:typeStatute refersTo="#act"/><finlex:categoryStatute
refersTo="#amending-statute"/><finlex:documentYear>2024</finlex:documentYear></proprietary>
</meta>
<preface><p><docNumber>702/2024</docNumber><docTitle>Laki tuloverolain muuttamisesta ja väliaikaisesta
muuttamisesta</docTitle></p></preface>
<preamble>
<formula name="enactingClause"><p>Eduskunnan päätöksen mukaisesti</p>
<blockContainer><block name="repeals"><i>kumotaan</i> tuloverolain (<affectedDocument
href="/akn/fi/act/statute/1992/1535">1535/1992</affectedDocument>) 58 §:n 6 momentti, 105 a § ja 131 §:n 3–5
momentti, </block><block name="repeals-originals">sellaisina kuin niistä ovat 58 §:n 6 momentti laissa
1515/2011, 105 a § laissa 1123/2022 ja 131 §:n 3 momentti laissa 728/2004,</block></blockContainer>
<blockContainer><block name="substitutions"><i>muutetaan</i> 35 b §:n 1 momentin 2 kohdan ruotsinkielinen
sanamuoto, 55 d §:n 1 ja 2 momentti, 69 c §, 100 §:n 2 momentti, 106 §, 124 §:n 3 momentti, 124 b §, 125 §:n 2
momentti, 127 a §:n 1 momentti, 127 b § sekä 127 f §, </block><block name="substitutions-originals">sellaisina
kuin ne ovat, 35 b §:n 1 momentin 2 kohdan ruotsinkielinen sanamuoto laissa 732/2019, 55 d §:n 1 ja 2 momentti
laissa 1318/2016, 69 c §, 127 a §:n 1 momentti ja 127 b § laissa 1557/2019, 100 §:n 2 momentti laissa 1123/2022,
106 § ja 125 §:n 2 momentti laissa 1194/2023, 124 §:n 3 momentti ja 124 b § laissa 1302/2022 sekä 127 f §
laeissa 1132/2021 ja 1194/2023, sekä</block></blockContainer>
<blockContainer><block name="insertions"><i>lisätään</i> lakiin uusi 53 c §, lakiin väliaikaisesti uusi 64 a §,
69 b §:ään, sellaisena kuin se on laissa 876/2017, uusi 3 momentti, lakiin uusi 69 d § sekä 125 §:ään,
sellaisena kuin se on laeissa 946/2008 ja 1194/2023, uusi 4 momentti seuraavasti: </block></blockContainer>
</formula>
</preamble>
<body>
<hcontainer finlex:outline="Säädöksen teksti" name="statuteProvisionsWrapper">
<chapter><num>2 luku</num><heading>Pääomatulon veronalaisuus</heading>
<section><num>69 b §</num><heading>Työnantajan kustantama koulutus</heading>
<hcontainer name="omission"/>
<subsection>
<content><p>Edellä 1 momentissa tarkoitettuna koulutuksena pidetään myös työnantajan työntekijälle kustantamaa
rajat ylittävään työskentelytilanteeseen liittyvää työntekijän kulttuuri-, kieli- ja muuta vastaavaa
valmennusta.</p></content>
</subsection>
</section>
<section><num>106 §</num><heading>Perusvähennys</heading>
<subsection>
<content><p>Jos verovelvollisen luonnollisen henkilön puhdas ansiotulo edellä mainittujen vähennysten jälkeen ei
ole 4 115 euron määrää suurempi, siitä on vähennettävä tämän tulon määrä. Jos puhtaan ansiotulon määrä
mainittujen vähennysten jälkeen ylittää täyden perusvähennyksen määrän, vähennystä pienennetään 18 prosentilla
yli menevän tulon määrästä.</p></content>
</subsection>
</section>
</chapter>
</hcontainer>
<hcontainer name="entryIntoForceStart"/>
<hcontainer eId="entryIntoForce" name="entryIntoForce">
<content><p>Tämä laki tulee voimaan 1 päivänä tammikuuta 2025. Lain 53 c § tulee voimaan 1 päivänä tammikuuta
2026. Lain 64 a § tulee voimaan 1 päivänä tammikuuta 2026 ja on voimassa 31 päivään joulukuuta 2029.
</p><p>Lakia sovelletaan ensimmäisen kerran vuodelta 2025 toimitettavassa verotuksessa. Lain 55 d §:ää
sovelletaan kuitenkin ensimmäisen kerran jo verovuodelta 2024 toimitettavassa verotuksessa. Lain 53 c ja 64 a
§:ää sovelletaan ensimmäisen kerran vuodelta 2026 toimitettavassa verotuksessa.</p></content>
</hcontainer>
<hcontainer finlex:outline="Esityöt ja allekirjoitukset" name="conclusions">
<hcontainer finlex:outline="Esityöt" name="preliminaryWork">
<content><p><ref href="/akn/fi/doc/government-proposal/2024/108">HE 108/2024</ref></p><p>VaVM 16/2024</p><p>EV
118/2024</p></content>
</hcontainer>
<hcontainer finlex:outline="Allekirjoitukset" name="signatures">
<content><p>Helsingissä 5.12.2024</p><p><signature><role refersTo="">Tasavallan Presidentti</role><person
refersTo="">Alexander Stubb</person></signature><signature><role refersTo="">Valtiovarainministeri</role><person
refersTo="">Riikka Purra</person></signature></p></content>
</hcontainer>
</hcontainer>
</body>
</act>
</akomaNtoso>
""".encode()

_AKN_BASE = "https://opendata.finlex.fi/finlex/avoindata/v1/akn/fi/act/statute-consolidated/1992/1535"
VERSION_LIST_PAYLOAD = json.dumps(
    {
        "act": "1992/1535",
        "versions": [
            {"akn_uri": f"{_AKN_BASE}/fin@{version}", "status": "MODIFIED"}
            for version in ("20211360", "20220426", "20231194", "20240600", "20240702", "20250377", "20260873")
        ]
        + [{"akn_uri": f"{_AKN_BASE}/swe@20150299", "status": "MODIFIED"}],
    }
).encode()

# Statute -> entry into force, as the newest version's amendedBy table gives it.
IN_FORCE = {
    "20211360": "2022-01-01",
    "20220426": "2022-07-01",
    "20231194": "2024-01-01",
    "20240600": "2025-01-01",
    "20240702": "2025-01-01",
    "20250377": "2027-01-01",
    "20260873": "2026-10-13",
}


def _ref(source_id: str, source_type: str = "consolidation", **metadata: object) -> SourceRef:
    return SourceRef(
        jurisdiction="FI",
        source_code="FI-FINLEX",
        source_id=source_id,
        source_type=source_type,
        metadata=dict(metadata),
    )


def _snapshot() -> Snapshot:
    return Snapshot(
        id=uuid4(),
        source_code="FI-FINLEX",
        url="https://opendata.finlex.fi/finlex/avoindata/v1/akn/fi/act/statute-consolidated/1992/1535/fin@latest",
        http_status=200,
        content_type="application/xml;charset=UTF-8",
        content_hash="0" * 64,
        raw_content=b"",
    )


def _provisions(payload: bytes) -> Provisions:
    root = akn.parse(payload)
    meta = akn.read_meta(root)
    return Provisions(akn.provisions(root), meta, start=meta.in_force_from, end=meta.in_force_until)


def _units(payload: bytes, source_id: str, **metadata: object) -> dict:
    doc = parse_finlex(payload, _ref(source_id, **metadata), _snapshot())
    return {unit.citation: unit for unit in doc.instruments[0].units}


def _text(version) -> str:
    return version.texts[0].content


# ---------------------------------------------------------------------------
# Which versions to fetch
# ---------------------------------------------------------------------------


def test_the_newest_text_of_a_versioned_act_only_plans_the_fetch():
    doc = parse_finlex(TVL_2026_PAYLOAD, _ref("1992/1535", "instrument"), _snapshot())
    # Nothing is loaded from it here: it comes back last, as fin@20260873, so
    # that every section is first dated by the oldest document printing it.
    assert doc.instruments == []
    (child,) = doc.metadata["child_refs"]
    assert child["source_id"] == "1992/1535/versions"
    assert child["source_type"] == "version_index"
    # The amending statutes' dates travel with the reference to the version list.
    assert child["metadata"]["in_force"]["20240702"] == "2025-01-01"
    assert child["metadata"]["in_force"]["20210619"] == "2021-07-01"
    assert "20091248" not in child["metadata"]["in_force"]  # Finlex has no date for it
    assert child["metadata"]["issued"]["20240702"] == "2024-12-05"
    assert child["metadata"]["own_start"] == "1993-01-01"


def test_the_version_list_keeps_finnish_versions_of_this_act():
    assert listed_versions(VERSION_LIST_PAYLOAD, "1992/1535") == [
        "20211360",
        "20220426",
        "20231194",
        "20240600",
        "20240702",
        "20250377",
        "20260873",
    ]
    # One page of the API's own answer is a bare array, gzip-compressed by the
    # gateway whether or not the client asked for it.
    page = gzip.compress(json.dumps([{"akn_uri": f"{_AKN_BASE}/fin@20150299", "status": "MODIFIED"}]).encode())
    assert listed_versions(page, "1992/1535") == ["20150299"]


def test_a_version_is_current_from_the_entry_into_force_of_its_statute():
    in_force = {key: date.fromisoformat(day) for key, day in IN_FORCE.items()}
    versions = list(IN_FORCE)
    # 1 January 2025: the highest-numbered version whose statute was in force.
    # fin@20240600 took effect the same day but lacks statute 702/2024.
    assert select_versions(versions, in_force, targets=(date(2025, 1, 1),)) == ["20240702", "20260873"]
    # fin@20250377 is named after a statute that starts in 2027: on 1 July 2025
    # the version current is still fin@20240702.
    assert select_versions(versions, in_force, targets=(date(2025, 7, 1),)) == ["20240702", "20260873"]
    # No version before the first one's statute took effect; the newest always.
    assert select_versions(versions, in_force, targets=(date(2021, 1, 1),)) == ["20260873"]
    assert select_versions(versions, in_force) == ["20211360", "20220426", "20231194", "20240702", "20260873"]
    assert POLICY_DATES[0] == date(2022, 1, 1)
    assert POLICY_DATES[-1] == date(2026, 7, 1)


def test_the_text_as_enacted_is_the_first_version_of_an_act_amended_later():
    # Finlex lists it as fin@ with no number; it is current from the act's own start.
    picked = select_versions(
        ["", "20260054"],
        {"20260054": date(2026, 5, 1)},
        own_start=date(2024, 1, 1),
        targets=(date(2025, 1, 1), date(2026, 7, 1)),
    )
    assert picked == ["", "20260054"]


def test_the_version_list_hands_each_version_the_day_the_next_one_was_made():
    ref = _ref("1992/1535/versions", "version_index", in_force=IN_FORCE, issued={"20220426": "2022-06-10"})
    doc = parse_finlex(VERSION_LIST_PAYLOAD, ref, _snapshot())
    children = doc.metadata["child_refs"]
    assert doc.instruments == []
    assert doc.metadata["versions_available"] == 7
    # Oldest first: the loader meets a section first in the document nearest its change.
    assert [child["source_id"] for child in children] == [
        "1992/1535/fin@20211360",
        "1992/1535/fin@20220426",
        "1992/1535/fin@20231194",
        "1992/1535/fin@20240702",
        "1992/1535/fin@20260873",
    ]
    assert all(child["source_type"] == "consolidation" for child in children)
    # The day the next version was issued; its entry into force when that is unknown.
    assert children[0]["metadata"] == {"until": "2022-06-10"}
    assert children[1]["metadata"] == {"until": "2024-01-01"}
    assert children[-1]["metadata"] == {}


def test_adapter_expand_carries_the_dates_to_the_version_list():
    adapter = FiAdapter()
    plan = parse_finlex(TVL_2026_PAYLOAD, _ref("1992/1535", "instrument"), _snapshot())
    (item,) = adapter.expand(plan)
    assert item.ref.source_id == "1992/1535/versions"
    assert item.ref.source_code == "FI-FINLEX"
    assert item.ref.metadata["in_force"]["20251141"] == "2026-01-01"
    index_ref = _ref("1992/1535/versions", "version_index", in_force=IN_FORCE)
    listed = parse_finlex(VERSION_LIST_PAYLOAD, index_ref, _snapshot())
    assert [work.ref.metadata for work in adapter.expand(listed)][-1] == {}
    assert adapter.expand(parse_finlex(TVL_2024_PAYLOAD, _ref("1992/1535/fin@20240702"), _snapshot())) == []


# ---------------------------------------------------------------------------
# Wordings and their dates
# ---------------------------------------------------------------------------


def test_slots_are_named_by_the_eid_without_its_statute_suffix():
    root = akn.parse(TVL_2026_PAYLOAD)
    sections = {s.get("eId"): s for s in root.iter(f"{akn.AKN}section")}
    assert slot_key(sections["part_3__chp_5__sec_106v20251141"], 0) == ("sec_106", "20251141")
    assert slot_key(sections["part_6__chp_1__sec_124"], 0) == ("sec_124", None)
    # An act as enacted carries no eId: sections are named from their number.
    enacted = akn.parse(AMENDING_PAYLOAD)
    assert [slot_key(s, 7)[0] for s in enacted.iter(f"{akn.AKN}section")] == ["sec_69b", "sec_106"]


@pytest.mark.parametrize(
    ("note", "expected"),
    [
        (
            "L:lla 393/2026 muutettu 3 momentti tuli voimaan 1.6.2026. Aiempi sanamuoto kuuluu:",
            (date(2026, 6, 1), None, False, ""),
        ),
        ("L:lla 377/2025 lisätty 34 c § tulee voimaan 1.1.2027.", (date(2027, 1, 1), None, True, "")),
        (
            "L:lla 390/2025 lisätty 9 a § on väliaikaisesti voimassa 1.1.2026–31.12.2026.",
            (date(2026, 1, 1), date(2026, 12, 31), True, ""),
        ),
        (
            "1 momentti on L:lla 873/2026 väliaikaisesti muutetussa muodossaan voimassa 13.10.2026–31.12.2026. "
            "Aiempi sanamuoto kuuluu:",
            (date(2026, 10, 13), date(2026, 12, 31), False, ""),
        ),
        (
            "L:lla 393/2026 muutettu 124 b § tuli voimaan 1.6.2026 ja on voimassa väliaikaisesti 31.12.2029 saakka "
            "(ks. L 1574/2019 ja L 1300/2022). Aiempi sanamuoto kuuluu:",
            (date(2026, 6, 1), date(2029, 12, 31), False, ""),
        ),
        # The verb is sometimes left out.
        ("L:lla 1241/2023 muutettu 2 momentti 1.4.2024. Aiempi sanamuoto kuuluu:", (date(2024, 4, 1), None, False, "")),
        # The earlier wording can be quoted in the note itself.
        (
            "L:lla 53/2026 muutettu johdantokappale tulee voimaan 1.5.2026. Aiempi sanamuoto kuuluu: "
            "Työttömyyskassoilla on velvollisuus ilmoittaa",
            (date(2026, 5, 1), None, False, "Työttömyyskassoilla on velvollisuus ilmoittaa"),
        ),
    ],
)
def test_an_editors_note_dates_the_wording_before_it(note, expected):
    assert read_note(note) == expected


@pytest.mark.parametrize(
    "note",
    [
        # About another act altogether: printed as a remark, dates nothing.
        "OsakeyhtiöL 734/1978 on kumottu L:lla 624/2006, ks. OsakeyhtiöL 624/2006 9 luku 16 § ja 12 luku 1 §.",
        "L sosiaalihuollon asiakkaan asemasta ja oikeuksista 812/2000 27 § on kumottu L:lla 1/2020, "
        "joka tuli voimaan 1.1.2021.",
        "4 momenttia sovelletaan 1.1.2023 lähtien.",
    ],
)
def test_a_note_about_something_else_dates_nothing(note):
    assert read_note(note) is None


def test_a_section_printed_in_three_wordings_is_three_states_not_one_text():
    provisions = _provisions(TVL_2026_PAYLOAD)
    periods = provisions.timeline(("part_3", "chp_5", "sec_106"))
    # 2024 from the amendedBy table (1194/2023), 2025 and 2026 from the notes.
    assert [(p.start, p.end) for p in periods] == [
        (date(2024, 1, 1), date(2025, 1, 1)),
        (date(2025, 1, 1), date(2026, 1, 1)),
        (date(2026, 1, 1), None),
    ]
    for period, amount in zip(periods, ("3 980", "4 115", "4 265"), strict=True):
        assert f"ei ole {amount} euron määrää suurempi" in period.state.lines[1]
    # Each state holds exactly one amount: the wordings are never mixed.
    assert all(" ".join(p.state.lines).count("euron määrää suurempi") == 1 for p in periods)
    # Before the oldest wording printed, the document does not say what the section was.
    assert provisions.state(("part_3", "chp_5", "sec_106"), date(2023, 6, 30)) == UNKNOWN


def test_a_state_takes_each_subsection_in_the_wording_of_its_day():
    provisions = _provisions(TVL_2026_PAYLOAD)
    path = ("part_6", "chp_1", "sec_124")
    periods = provisions.timeline(path)
    # 3 momentti was reworded for 2023, 2025 and June 2026; the rest stood still.
    assert [p.start for p in periods] == [date(2023, 1, 1), date(2025, 1, 1), date(2026, 6, 1)]
    rates = [line.rsplit(" on ", 1)[1] for p in periods for line in p.state.lines if "kiinteistöstä" in line]
    assert rates == ["4,68. (29.12.2022/1302)", "4,67. (5.12.2024/702)", "4,66. (22.5.2026/393)"]
    lines = periods[-1].state.lines
    # The number leads the heading, whose own label Finlex prints inline.
    assert lines[0] == "124 § Veron määräytyminen (10.7.1998/533)"
    # A reworded subsection ends with the label of its statute, as on finlex.fi.
    assert lines[1].startswith("Pääomatulosta suoritetaan tuloveroa 30 prosenttia (pääomatulon tuloveroprosentti).")
    assert "Yhteisön tuloveroprosentti on 20." in lines[1]
    assert lines[1].endswith("säädetään verontilityslaissa. (21.12.2016/1323)")
    assert periods[-1].state.statutes == ("19980533", "20161323", "20260393")


def test_a_statute_missing_from_the_table_is_dated_by_its_commencement_clause():
    provisions = _provisions(TVL_2026_PAYLOAD)
    section = provisions.newest(("part_6", "chp_1", "sec_124"))[-1]
    heading = section.slot("heading")
    # 533/1998 is not in this excerpt's amendedBy table: «tulee voimaan 1 päivänä elokuuta 1998».
    assert heading.wordings[0].start == date(1998, 8, 1)


def test_a_temporary_section_holds_for_its_window_and_is_absent_between():
    provisions = _provisions(TVL_2026_PAYLOAD)
    path = ("part_2", "chp_1", "sec_9a")
    periods = provisions.timeline(path)
    # «oli väliaikaisesti voimassa 1.1.2024–31.12.2025», «on … 1.1.2026–31.12.2026».
    assert [(p.start, p.end) for p in periods] == [
        (date(2024, 1, 1), date(2026, 1, 1)),
        (date(2026, 1, 1), date(2027, 1, 1)),
    ]
    assert "9 a § (21.12.2023/1194) Määräaikainen vuosina 2024 ja 2025" in periods[0].state.lines[0]
    # «lisätty»: nothing stood there before, and nothing after the window.
    assert provisions.state(path, date(2023, 12, 31)) == ABSENT
    assert provisions.state(path, date(2027, 1, 1)) == ABSENT


def test_a_repealed_section_is_a_placeholder_from_the_day_the_repeal_took_effect():
    provisions = _provisions(TVL_2026_PAYLOAD)
    earlier, repealed = provisions.timeline(("part_3", "chp_5", "sec_105a"))
    assert (earlier.start, earlier.end) == (date(2023, 1, 1), date(2025, 1, 1))
    assert "enimmäismäärä on kuitenkin 3 570 euroa" in earlier.state.lines[-1]
    assert (repealed.start, repealed.end) == (date(2025, 1, 1), None)
    assert repealed.state.repealed
    # «, joka tuli voimaan 1.1.2025. Aiempi sanamuoto kuuluu:» is left to the validity.
    assert repealed.state.lines == ("105 a § on kumottu L:lla 5.12.2024/702.",)


def test_a_repeal_is_the_same_state_however_the_document_words_it():
    # fin@20211360: «… ja tulee voimaan 1.1.2023. Aiempi sanamuoto kuuluu:».
    # fin@20240702: «104 § on kumottu L:lla 29.6.2021/619.» — the day has gone,
    # and the table dates statute 619/2021 from 1 July 2021.
    early = _provisions(SEC_104_OF_2021).timeline(("part_3", "chp_5", "sec_104"))
    late = _provisions(TVL_2024_PAYLOAD).timeline(("part_3", "chp_5", "sec_104"))
    assert [(p.start, p.state.repealed) for p in early] == [(date(1993, 1, 1), False), (date(2023, 1, 1), True)]
    assert [(p.start, p.state.repealed) for p in late] == [(date(2021, 7, 1), True)]
    # Same identity: the loader keeps the row it met first, dated 1 January 2023.
    assert early[1].identity == late[0].identity
    assert early[1].state.lines == late[0].state.lines == ("104 § on kumottu L:lla 29.6.2021/619.",)


def test_a_chain_of_wordings_interrupted_by_another_section_is_still_one_section():
    provisions = _provisions(INTERRUPTED_CHAIN_PAYLOAD)
    # 105 a § and 105 §: two units, not three — the two wordings of 105 a §
    # printed after 105 § are not a second, still-in-force 105 a §.
    assert provisions.unit_paths() == [("part_3", "chp_5", "sec_105a"), ("part_3", "chp_5", "sec_105")]
    before, after = provisions.timeline(("part_3", "chp_5", "sec_105a"))
    assert (before.start, before.end) == (date(2008, 1, 1), date(2023, 1, 1))
    assert before.state.lines[0] == "105 a § (20.12.1996/1126) Kunnallisverotuksen ansiotulovähennys"
    # Three wordings share 1 January 2023: 619/2021's (16 000 euros), its
    # repeal by 1124/2022, and 1123/2022's (14 000). The one printed first
    # holds — the Country Report has the allowance in 2023 and 2024, at 14 000.
    assert (after.start, after.end) == (date(2023, 1, 1), None)
    assert not after.state.repealed
    assert "ylittäessä 14 000 euroa" in after.state.lines[1]
    assert after.state.statutes == ("20221123",)
    units = _units(INTERRUPTED_CHAIN_PAYLOAD, "1992/1535/fin@20221315")
    assert list(units) == ["TVL 105 a §", "TVL 105 §"]


def test_an_element_whose_note_names_another_provision_is_not_a_wording_of_its_eid():
    root = akn.parse(STRAY_EID_PAYLOAD)
    served = [e.get("eId").rsplit("__", 1)[-1] for e in root.iter(f"{akn.AKN}subsection")]
    # The fifth subsection printed carries the eId of the first.
    assert served == [
        "subsec_1v20191218",
        "subsec_2v20191218",
        "subsec_3v20191218",
        "subsec_4v20220559",
        "subsec_1v20221226",
    ]

    provisions = _provisions(STRAY_EID_PAYLOAD)
    year_2023, after = provisions.timeline(("sec_7",))
    assert [(p.start, p.end) for p in (year_2023, after)] == [
        (date(2023, 1, 1), date(2024, 1, 1)),
        (date(2024, 1, 1), None),
    ]
    # «lisätty 5 momentti»: a fifth subsection for 2023, whatever its eId says.
    # Taken as a wording of subsec_1 it would have replaced the amount itself.
    assert len(year_2023.state.lines) == 6
    assert year_2023.state.lines[:2] == (
        "7 § (4.12.2019/1218) Lapsilisän määrä",
        "Lapsilisä on lasta kohden 94,88 euroa kalenterikuukaudessa.",
    )
    assert year_2023.state.lines[3].startswith(
        "Yksinhuoltajan lapsesta lapsilisä maksetaan korotettuna 63,30 eurolla kalenterikuukaudessa."
    )
    assert year_2023.state.lines[5] == (
        "Poiketen siitä, mitä 3 ja 4 momentissa säädetään, yksinhuoltajan lapsesta maksettava korotus "
        "vuonna 2023 on 68,30 euroa kalenterikuukaudessa. (20.12.2022/1226)"
    )
    assert year_2023.state.statutes == ("20191218", "20220559", "20221226")
    # It lapses with 2023 and the section reads on without it.
    assert after.state.lines == year_2023.state.lines[:5]
    assert after.state.statutes == ("20191218", "20220559")
    # 4 momentti is printed in its wording of 2023 only: what 7 § said before
    # is not in this document.
    assert provisions.state(("sec_7",), date(2022, 12, 31)) == UNKNOWN


def test_a_wording_that_holds_again_after_a_temporary_one_is_a_version_of_its_own():
    provisions = _provisions(TVL_2026_PAYLOAD)
    before, temporary, after = provisions.timeline(("part_3", "chp_2", "sec_33b"))
    # «… väliaikaisesti muutetussa muodossaan voimassa 8.12.2025–31.12.2027.»
    assert [(p.start, p.end) for p in (before, temporary, after)] == [
        (date(2014, 1, 1), date(2025, 12, 8)),
        (date(2025, 12, 8), date(2028, 1, 1)),
        (date(2028, 1, 1), None),
    ]
    assert temporary.state.statutes == ("20040716", "20251086")
    assert temporary.state.lines[1].endswith("mainitun lain 3 §:n 9 momentin mukaisella arvolla. (5.12.2025/1086)")
    # The temporary wording lapses and the section reads as it did before: the
    # same text a second time, which is a version of its own.
    assert before.state.lines == after.state.lines
    assert after.state.lines[1].endswith("15 prosenttia verovapaata tuloa. (30.12.2013/1237)")
    assert (before.again, after.again) == (False, True)
    assert after.identity == f"{before.identity}@2028-01-01"

    # The document, made in 2026, vouches for the temporary wording and its end.
    units = _units(TVL_2026_PAYLOAD, "1992/1535/fin@20260873")
    now, then = units["TVL 33 b §"].versions
    assert (now.valid_from, now.valid_to) == (date(2025, 12, 8), date(2028, 1, 1))
    assert (then.valid_from, then.valid_to) == (date(2028, 1, 1), None)
    assert then.source_version_id == f"1992/1535/part_3.chp_2.sec_33b:{after.identity}"
    assert then.amendment_note["statutes"] == ["716/2004", "1237/2013"]


def test_a_section_of_a_replaced_chapter_keeps_its_own_number_and_ends_with_the_chapter():
    provisions = _provisions(REPLACED_CHAPTER_PAYLOAD)
    # 12 § exists in the old wording of chapter 9 only: it is found through that
    # wording, and read with its own number — not, one level short, the chapter's.
    old_chapter, old_section = provisions.newest(("part_3", "chp_9", "sec_12"))[1:]
    assert (old_chapter.statute, old_section.statute) == (None, "20140678")
    with pytest.raises(KeyError, match=r"no wording of part_3\.chp_9\.sec_99"):
        provisions.newest(("part_3", "chp_9", "sec_99"))
    (adoptive,) = provisions.timeline(("part_3", "chp_9", "sec_12"))
    assert (adoptive.start, adoptive.end) == (date(2015, 1, 1), date(2022, 8, 1))
    # 1 § is in both: one unit, the old text (1 momentti as statute 1197/2013
    # left it) until the new chapter starts.
    before, after = provisions.timeline(("part_3", "chp_9", "sec_1"))
    assert (before.start, before.end, before.state.lines[0]) == (
        date(2014, 1, 1),
        date(2022, 8, 1),
        "1 § Oikeus vanhempainpäivärahaan",
    )
    assert (after.start, after.end, after.state.lines[0]) == (
        date(2022, 8, 1),
        None,
        "1 § (14.1.2022/28) Oikeus raskausrahaan",
    )

    units = _units(REPLACED_CHAPTER_PAYLOAD, "2004/1224/fin@20220503")
    # Sections restart at 1 § in each chapter: cited with the chapter, never
    # with the part — and the form does not change because a chapter is
    # printed twice in this version.
    assert list(units) == ["SVL 8 luku 1 §", "SVL 9 luku 1 §", "SVL 9 luku 12 §"]
    assert units["SVL 9 luku 12 §"].path == "part_3.chp_9.sec_12"
    assert units["SVL 9 luku 12 §"].metadata == {
        "osa": "III OSA PÄIVÄRAHAETUUDET",
        "luku": "9 luku Vanhempainpäivärahat",
    }


def test_an_earlier_wording_printed_under_a_numbered_copy_of_the_eid_is_the_same_section():
    provisions = _provisions(REENACTED_SECTION_PAYLOAD)
    # «…sec_14v20220678» and, after «Aiempi sanamuoto kuuluu:», «…sec_14v20220678_2»:
    # one 14 §, not a second one that reads «on kumottu» while the first is in force.
    assert provisions.unit_paths() == [("chp_4", "sec_12"), ("chp_4a", "sec_14")]
    new, repealed = provisions.newest(("chp_4a", "sec_14"))[-1], None
    slot = provisions.newest(("chp_4a",))[0].slot("sec_14")
    new, repealed = slot.wordings
    assert (new.start, new.added, new.placeholder) == (date(2023, 1, 1), True, False)
    # No day in «14 § on kumottu L:lla 30.12.2015/1653.»: statute 1653/2015
    # took effect on 1 January 2016 — not 2023, which the eId's suffix would give.
    assert (repealed.start, repealed.placeholder) == (date(2016, 1, 1), True)
    (period,) = provisions.timeline(("chp_4a", "sec_14"))
    assert (period.start, period.end, period.state.repealed) == (date(2023, 1, 1), None, False)
    assert period.state.lines[0] == "14 § (8.7.2022/678) Työnantajan muutosturvamaksu"

    units = _units(REENACTED_SECTION_PAYLOAD, "1998/555/fin@20220891")
    # Straight-through numbering: no chapter in the citation, and nothing marked «(2)».
    # An act with no certain short label is cited by its title and number.
    assert list(units) == [
        "Laki työttömyysetuuksien rahoituksesta (555/1998) 12 §",
        "Laki työttömyysetuuksien rahoituksesta (555/1998) 14 §",
    ]


def test_a_section_is_the_section_its_printed_number_says_whatever_its_eid():
    root = akn.parse(MISKEYED_SECTION_PAYLOAD)
    sections = {s.get("eId"): s for s in root.iter(f"{akn.AKN}section")}
    # Served as «…sec_6v20231300», printed «4 §»: it is 4 §, in statute 1300/2023's wording.
    assert slot_key(sections["part_2__chp_5__sec_6v20231300"], 0) == ("sec_4", "20231300")
    assert slot_key(sections["part_2__chp_5__sec_6v20131049"], 0) == ("sec_6", "20131049")

    units = _units(MISKEYED_SECTION_PAYLOAD, "2002/1290/fin@20240401")
    assert list(units) == ["TTL 5 luku 1 §", "TTL 5 luku 4 §", "TTL 5 luku 6 §", "TTL 6 luku 1 §"]
    work_condition, entrepreneur = units["TTL 5 luku 4 §"], units["TTL 5 luku 6 §"]
    assert work_condition.path == "part_2.chp_5.sec_4"
    (wording,) = work_condition.versions
    assert wording.valid_from == date(2024, 1, 1)
    assert _text(wording).startswith("4 § (28.12.2023/1300) Palkansaajan työssäoloehdon kertyminen\n")
    assert "vähintään 930 euroa" in _text(wording)
    # By the eId that text would have been the wording of 6 § from 2024 on.
    (own,) = entrepreneur.versions
    assert own.valid_from == date(2014, 1, 1)
    assert "Yrittäjän oikeus työttömyyspäivärahaan" in _text(own)
    assert "930 euroa" not in _text(own)
    assert entrepreneur.citation == own.citation_label == "TTL 5 luku 6 §"
    assert _text(own).startswith("6 § (20.12.2013/1049) Yrittäjän oikeus työttömyyspäivärahaan\n")
    # The amount the statute prints. The amount paid is this one raised by the
    # national pension index, and no act states it.
    amount = _text(units["TTL 6 luku 1 §"].versions[0])
    assert "Peruspäiväraha on 33,33 euroa päivältä. (4.12.2019/1217)" in amount


def test_a_number_printed_without_its_space_is_cited_with_it():
    units = _units(NUMBER_TYPO_PAYLOAD, "2002/1290/fin@20211015")
    # «1§» in the source: the citation and the path, which are keys, are those
    # of «1 §»; the text is left as printed.
    assert list(units) == ["TTL 5 luku 1 §", "TTL 13 luku 1 §"]
    information = units["TTL 13 luku 1 §"]
    assert information.path == "part_6.chp_13.sec_1"
    (wording,) = information.versions
    assert wording.citation_label == "TTL 13 luku 1 §"
    assert _text(wording).startswith("1§ Oikeus tietojen saamiseen\nKansaneläkelaitoksen on ilmoitettava ")
    # 3 momentti, the one kept in this excerpt, is statute 254/2020's.
    assert wording.valid_from == date(2020, 4, 20)


def test_a_document_is_believed_for_its_own_time_only():
    periods = _provisions(TVL_2026_PAYLOAD).timeline(("part_3", "chp_5", "sec_106"))
    # Made on 9 October 2026: what ended before is another document's to say.
    assert [p.start for p in vouched(periods, since=date(2026, 10, 9), until=None)] == [date(2026, 1, 1)]
    # A version made on 5 December 2024 and followed by one made on 27 June
    # 2025 vouches for the law of its day and for 2025, leaves 2026 to the
    # next, and leaves its own last period open for that one to close.
    kept = vouched(periods, since=date(2024, 12, 5), until=date(2025, 6, 27))
    assert [(p.start, p.end) for p in kept] == [(date(2024, 1, 1), date(2025, 1, 1)), (date(2025, 1, 1), None)]
    assert vouched(periods, since=None, until=None) == periods


# ---------------------------------------------------------------------------
# One consolidated version
# ---------------------------------------------------------------------------


def test_consolidation_parses_instrument_metadata():
    doc = parse_finlex(TVL_2024_PAYLOAD, _ref("1992/1535/fin@20240702"), _snapshot())
    instrument = doc.instruments[0]
    assert instrument.jurisdiction == "FI"
    assert instrument.source_code == "FI-FINLEX"
    assert instrument.instrument_type == "laki"
    # Year first, as in every Finlex URL; the citation form is kept beside it.
    assert instrument.national_id == "1992/1535"
    assert instrument.metadata["saadosnumero"] == "1535/1992"
    assert instrument.title == {"fi": "Tuloverolaki"}
    assert instrument.eli == "http://data.finlex.fi/eli/sd/1992/1535/ajantasa"
    assert instrument.adoption_date == date(1992, 12, 30)
    assert instrument.metadata["finlex_url"] == "https://www.finlex.fi/fi/lainsaadanto/1992/1535"
    assert instrument.metadata["version"] == "20240702"
    assert instrument.metadata["authoritative"] is False
    assert instrument.metadata["administrative_branch"] == "Valtiovarainministeriö"
    assert doc.metadata == {"sections": 3, "collection": "statute-consolidated", "version": "20240702"}


def test_consolidation_splits_sections_with_ltree_safe_paths_and_short_citations():
    units = _units(TVL_2026_PAYLOAD, "1992/1535/fin@20260873")
    assert list(units) == ["TVL 9 a §", "TVL 33 b §", "TVL 61 a §", "TVL 105 a §", "TVL 106 §", "TVL 124 §"]
    tariff = units["TVL 124 §"]
    assert tariff.unit_type == "pykala"
    assert tariff.path == "part_6.chp_1.sec_124"
    assert tariff.path.replace(".", "").replace("_", "").isalnum()
    assert tariff.national_id == "1992/1535/part_6.chp_1.sec_124"
    assert tariff.metadata == {"osa": "VI OSA VERO", "luku": "1 luku Valtionvero ja yhteisön tulovero"}
    assert units["TVL 9 a §"].path == "part_2.chp_1.sec_9a"


def test_a_version_vouches_for_the_law_of_its_day_and_what_was_then_to_come():
    # fin@20240702 was made on 5 December 2024; the next version ingested on 27 June 2025.
    units = _units(TVL_2024_PAYLOAD, "1992/1535/fin@20240702", until="2025-06-27")
    year_2024, year_2025 = units["TVL 106 §"].versions
    assert (year_2024.valid_from, year_2024.valid_to) == (date(2024, 1, 1), date(2025, 1, 1))
    assert "ei ole 3 980 euron määrää suurempi" in _text(year_2024)
    # Open: the next version closes it if the law moves again.
    assert (year_2025.valid_from, year_2025.valid_to) == (date(2025, 1, 1), None)
    assert "ei ole 4 115 euron määrää suurempi" in _text(year_2025)
    assert year_2025.status is VersionStatus.IN_FORCE
    assert year_2025.amendment_note == {
        "statutes": ["702/2024"],
        "finlex_note": "L:lla 702/2024 muutettu 106 § tuli voimaan 1.1.2025.",
        "finlex_version": "20240702",
    }
    assert all(v.fetch_snapshot_id for v in units["TVL 106 §"].versions)


def test_a_section_unchanged_between_two_versions_is_the_same_version():
    older = _units(TVL_2024_PAYLOAD, "1992/1535/fin@20240702", until="2025-06-27")
    newer = _units(TVL_2026_PAYLOAD, "1992/1535/fin@20260873")
    # The newest version, made in October 2026, keeps only what holds then.
    (current,) = newer["TVL 106 §"].versions
    assert current.valid_from == date(2026, 1, 1)
    assert "4 265" in _text(current)
    assert current.source_version_id not in {v.source_version_id for v in older["TVL 106 §"].versions}
    # 105 a § is repealed in both: one source_version_id, so the loader's row is
    # found again instead of a second, overlapping one being inserted.
    (repeal_then,) = [v for v in older["TVL 105 a §"].versions if v.status is VersionStatus.REPEALED]
    (repeal_now,) = newer["TVL 105 a §"].versions
    assert repeal_then.source_version_id == repeal_now.source_version_id
    assert repeal_then.valid_from == repeal_now.valid_from == date(2025, 1, 1)
    assert repeal_now.source_version_id.startswith("1992/1535/part_3.chp_5.sec_105a:")


def test_section_text_carries_the_commencement_clauses_of_its_statutes():
    units = _units(TVL_2026_PAYLOAD, "1992/1535/fin@20260873")
    content = _text(units["TVL 106 §"].versions[0])
    lines = content.split("\n")
    assert lines[0] == "106 § (5.12.2025/1141) Perusvähennys"
    assert lines[2] == "Muutossäädösten voimaantulo ja soveltaminen:"
    # The clause says which tax year the wording first applies to.
    assert lines[3].startswith("5.12.2025/1141: Tämä laki tulee voimaan 1 päivänä tammikuuta 2026. Lakia ")
    assert "ensimmäisen kerran vuodelta 2026 toimitettavassa verotuksessa." in lines[3]
    # Its transitional rules for other sections (company bicycles) are cut, and marked.
    assert "Polkupyöräetuihin" not in content
    assert lines[3].endswith("[…]")
    # A short clause is quoted whole, preparatory works included.
    older = _units(TVL_2024_PAYLOAD, "1992/1535/fin@20240702", until="2025-06-27")
    assert _text(older["TVL 106 §"].versions[0]).endswith("HE 34/2023, VaVM 8/2023, EV 46/2023")


def test_editors_remarks_are_printed_but_marked_as_theirs():
    units = _units(TVL_2026_PAYLOAD, "1992/1535/fin@20260873")
    remark = (
        "TapaturmavakuutusL 608/1948 on kumottu Työtapaturma- ja ammattitautiL:lla 459/2015. "
        "PotilasvahinkoL 585/1986 on kumottu PotilasvakuutusL:lla 948/2019. "
        "LiikennevakuutusL 279/1959 on kumottu LiikennevakuutusL:lla 460/2016."
    )
    # The section still names three repealed acts; the editors say so after it.
    assert _text(units["TVL 61 a §"].versions[0]).split("\n")[-1] == f"[Finlex: {remark}]"
    content = _text(units["TVL 124 §"].versions[0])
    # A note that dates a wording is not text: it is in the version's amendment note.
    assert b"Aiempi sanamuoto kuuluu" in TVL_2026_PAYLOAD
    assert "Aiempi sanamuoto kuuluu" not in content
    assert "muutettu 3 momentti tuli voimaan" not in content
    # A cross-heading above the section is not the section's text.
    assert "Yleisiä säännöksiä</crossHeading>".encode() in TVL_2026_PAYLOAD
    assert "Yleisiä säännöksiä" not in content


def test_gzip_payload_is_inflated():
    units = _units(gzip.compress(TVL_2026_PAYLOAD), "1992/1535/fin@20260873")
    assert "TVL 106 §" in units


# ---------------------------------------------------------------------------
# Acts with no versions: yearly acts, decrees, acts as enacted
# ---------------------------------------------------------------------------


def test_a_never_amended_act_is_one_version_from_its_entry_into_force():
    doc = parse_finlex(SCALE_2025_PAYLOAD, _ref("2024/701", "instrument"), _snapshot())
    # No version in its URI: the bare id is the text itself, not a plan.
    instrument = doc.instruments[0]
    assert instrument.national_id == "2024/701"
    assert instrument.publication_date == date(2024, 12, 10)
    assert doc.metadata.get("child_refs") is None
    scale, commencement = instrument.units
    # An act outside the table is cited by its title and number.
    assert scale.citation == "Laki vuoden 2025 tuloveroasteikosta (701/2024) 1 §"
    assert scale.path == "sec_1"
    (version,) = scale.versions
    assert (version.valid_from, version.valid_to) == (date(2025, 1, 1), None)
    assert commencement.versions[0].texts[0].content == "2 § Tämä laki tulee voimaan 1 päivänä tammikuuta 2025."


def test_table_rows_stay_on_one_line_with_plain_spaces():
    doc = parse_finlex(SCALE_2025_PAYLOAD, _ref("2024/701", "instrument"), _snapshot())
    content = doc.instruments[0].units[0].versions[0].texts[0].content
    assert content.startswith("1 § Vuodelta 2025 toimitettavassa verotuksessa määrätään tuloverolain (1535/1992)")
    columns = (
        "Verotettava ansiotulo, euroa",
        "Vero alarajan kohdalla, euroa",
        "Vero alarajan ylittävästä tulon osasta, %",
    )
    assert f"| {' | '.join(columns)} |" in content.split("\n")
    # The no-break spaces of «21 200» and the stray leading space are plain now.
    assert "| 21 200 | 2 679,68 | 19 |" in content
    assert "| 150 000 | 48 943,68 | 44,25 |" in content
    assert " " not in content


def test_an_act_repealed_before_it_took_effect_has_no_text_to_cite():
    doc = parse_finlex(SCALE_2023_NEVER_IN_FORCE, _ref("2021/620", "instrument"), _snapshot())
    instrument = doc.instruments[0]
    # Two acts are titled «Laki vuoden 2023 tuloveroasteikosta». This one's
    # 13,26 % band must never answer for 2023.
    assert instrument.title == {"fi": "Laki vuoden 2023 tuloveroasteikosta"}
    assert instrument.units == []
    assert instrument.metadata["never_in_force"] is True
    assert instrument.metadata["repealed_by"] == "1122/2022"
    assert instrument.metadata["repealed_from"] == "2023-01-01"


def test_a_temporary_act_ends_the_day_after_its_last_day_in_force():
    units = _units(RATES_2025_PAYLOAD, "2024/694")
    (version,) = units["Laki sairausvakuutusmaksujen maksuprosenteista vuonna 2025 (694/2024) 3 §"].versions
    assert (version.valid_from, version.valid_to) == (date(2024, 12, 9), date(2026, 1, 1))
    assert "on 1,87 prosenttia" in _text(version)


def test_a_ministerial_decree_is_ingested_like_an_act():
    doc = parse_finlex(DECREE_PAYLOAD, _ref("2024/621", "instrument"), _snapshot())
    instrument = doc.instruments[0]
    # typeStatute only says decree; the issuer is in the title.
    assert instrument.instrument_type == "ministerion_asetus"
    assert instrument.metadata["type_statute"] == "decree"
    assert instrument.metadata["preamble"].startswith(
        "Sosiaali- ja terveysministeriön päätöksen mukaisesti säädetään työntekijän eläkelain (395/2006) "
        "153 §:n 2 momentin ja "
    )
    assert instrument.metadata["preamble"].endswith("153 § 2 momentti laissa 945/2016:")
    rates = instrument.units[0]
    title = "Sosiaali- ja terveysministeriön asetus työntekijän työeläkevakuutusmaksuprosenteista vuonna 2025"
    assert instrument.title == {"fi": title}
    assert rates.citation == f"{title} (621/2024) 1 §"
    (version,) = rates.versions
    assert version.valid_from == date(2025, 1, 1)
    assert "työeläkevakuutusmaksuprosentti on 7,15" in _text(version)
    assert "on 8,65 vuonna 2025." in _text(version)


def test_an_amending_statute_is_read_as_enacted():
    doc = parse_finlex(AMENDING_PAYLOAD, _ref("2024/702", "instrument"), _snapshot())
    instrument = doc.instruments[0]
    assert instrument.eli == "http://data.finlex.fi/eli/sd/2024/702/alkup"
    assert instrument.metadata["collection"] == "statute"
    assert instrument.metadata["authoritative"] is True
    assert instrument.metadata["finlex_url"] == "https://www.finlex.fi/fi/lainsaadanto/saadoskokoelma/2024/702"
    assert instrument.metadata["preamble"].startswith(
        "Eduskunnan päätöksen mukaisesti kumotaan tuloverolain (1535/1992) 58 §:n 6 momentti, 105 a § ja "
    )
    short = "Laki tuloverolain muuttamisesta ja väliaikaisesta muuttamisesta (702/2024)"
    assert [unit.citation for unit in instrument.units] == [
        f"{short} 69 b §",
        f"{short} 106 §",
        f"{short} voimaantulosäännös",
    ]
    training, allowance, commencement = instrument.units
    assert training.path == "chp_2.sec_69b"
    # What the amending act leaves out of the amended section stays marked.
    assert _text(training.versions[0]).split("\n")[:2] == [
        "69 b § Työnantajan kustantama koulutus",
        "– – – – – – – – – – – – – –",
    ]
    assert _text(training.versions[0]).split("\n")[2].startswith("Edellä 1 momentissa tarkoitettuna koulutuksena ")
    (version,) = allowance.versions
    # From the act's own «Tämä laki tulee voimaan …» — not until 2029, which is
    # the end the same clause gives 64 a § alone.
    assert (version.valid_from, version.valid_to) == (date(2025, 1, 1), None)
    assert version.amendment_note == {"statutes": [], "as_enacted": True}
    # The clause travels with each section: it says which tax year the wording is for.
    assert _text(version).split("\n")[-1] == (
        "Voimaantulo: Tämä laki tulee voimaan 1 päivänä tammikuuta 2025. Lain 53 c § tulee voimaan 1 päivänä "
        "tammikuuta 2026. Lain 64 a § tulee voimaan 1 päivänä tammikuuta 2026 ja on voimassa 31 päivään "
        "joulukuuta 2029. Lakia sovelletaan ensimmäisen kerran vuodelta 2025 toimitettavassa verotuksessa. "
        "Lain 55 d §:ää sovelletaan kuitenkin ensimmäisen kerran jo verovuodelta 2024 toimitettavassa "
        "verotuksessa. Lain 53 c ja 64 a §:ää sovelletaan ensimmäisen kerran vuodelta 2026 toimitettavassa "
        "verotuksessa."
    )
    assert commencement.unit_type == "voimaantulosaannos"
    assert "Helsingissä" not in _text(commencement.versions[0])


def test_a_consolidated_record_with_no_text_sends_the_run_to_the_act_as_enacted():
    doc = parse_finlex(EMPTY_RECORD_PAYLOAD, _ref("2021/1016", "instrument"), _snapshot())
    # Nothing to load from a record that is dates only — and no empty shell either.
    assert doc.instruments == []
    (child,) = doc.metadata["child_refs"]
    assert child["source_id"] == "2021/1016/alkup"
    assert child["source_type"] == "instrument"
    # The dates Finlex states here are all the as-enacted text will ever get.
    assert child["metadata"] == {"in_force_from": "2022-01-01", "in_force_until": "2022-12-31"}
    (item,) = FiAdapter().expand(doc)
    assert item.ref.metadata == child["metadata"]
    # A record empty in both collections is an error, not a loop.
    with pytest.raises(ValueError, match="holds no text"):
        parse_finlex(EMPTY_RECORD_PAYLOAD, _ref("2021/1016/alkup", "instrument"), _snapshot())


def test_the_act_as_enacted_takes_the_validity_its_consolidated_record_stated():
    stated = {"in_force_from": "2022-01-01", "in_force_until": "2022-12-31"}
    doc = parse_finlex(ENACTED_DECREE_PAYLOAD, _ref("2021/1016/alkup", "instrument", **stated), _snapshot())
    instrument = doc.instruments[0]
    assert instrument.national_id == "2021/1016"
    assert instrument.instrument_type == "valtioneuvoston_asetus"
    (version,) = instrument.units[0].versions
    assert (version.valid_from, version.valid_to) == (date(2022, 1, 1), date(2023, 1, 1))
    assert "on 1,34 prosenttia" in _text(version)
    assert version.amendment_note == {"statutes": [], "as_enacted": True}
    # Left to itself the text says the same, in its own commencement section.
    alone = parse_finlex(ENACTED_DECREE_PAYLOAD, _ref("2021/1016", "instrument"), _snapshot())
    (own,) = alone.instruments[0].units[0].versions
    assert (own.valid_from, own.valid_to) == (date(2022, 1, 1), date(2023, 1, 1))


def test_an_archived_refusal_replays_as_nothing():
    # `cli reparse` hands the parser every archived snapshot, the consolidated
    # collection's 404 for an amending statute among them (empty body).
    refused = _snapshot().model_copy(update={"http_status": 404})
    doc = parse_finlex(b"", _ref("2024/702", "instrument"), refused)
    assert doc.instruments == []
    assert FiAdapter().expand(doc) == []
    assert doc.metadata == {"skipped_http_status": 404}


def test_text_language_is_finnish():
    doc = parse_finlex(SCALE_2025_PAYLOAD, _ref("2024/701", "instrument"), _snapshot())
    assert doc.instruments[0].units[0].versions[0].texts[0].lang == "fi"


# ---------------------------------------------------------------------------
# Adapter, resolver, canary
# ---------------------------------------------------------------------------


def test_adapter_constructs_with_zero_args_and_declares_its_source():
    adapter = FiAdapter()
    assert adapter.jurisdiction == "FI"
    # The Nomoscope scout invokes the CLI without --source-code.
    assert adapter.default_source_code == "FI-FINLEX"
    assert adapter.source_code_for("1992/1535") == "FI-FINLEX"
    assert dict(adapter.contributed_kinds)["valtioneuvoston_asetus"].value == "government_regulation"


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://www.finlex.fi/fi/lainsaadanto/1992/1535", "1992/1535"),
        ("https://www.finlex.fi/sv/lagstiftning/1992/1535#chp_1", "1992/1535"),
        ("https://www.finlex.fi/en/legislation/1992/1535", "1992/1535"),
        ("https://www.finlex.fi/fi/lainsaadanto/saadoskokoelma/2024/702", "2024/702"),
        ("http://data.finlex.fi/eli/sd/1992/1535/ajantasa", "1992/1535"),
        (f"{_AKN_BASE}/fin@latest", "1992/1535"),
        # The portal numbers its case law and government proposals the same way.
        ("https://www.finlex.fi/fi/oikeuskaytanto/korkein-hallinto-oikeus/ennakkopaatokset/2024/12", None),
        ("https://www.finlex.fi/fi/hallituksen-esitykset/2024/108", None),
    ],
)
def test_url_source_finds_a_statute_id_only_where_the_url_is_a_statutes(url, expected):
    match = FI_URL_SOURCE.id_pattern.search(url)
    assert (match.group(0) if match else None) == expected
    # The scout harvests with findall: the whole id, no capture groups.
    assert FI_URL_SOURCE.id_pattern.findall(url) == ([expected] if expected else [])


@pytest.mark.parametrize(
    ("citation", "expected"),
    [
        ("TVL 124 §", "1992/1535"),
        ("tuloverolain (1535/1992) 106 §", "1992/1535"),
        ("Sairausvakuutuslaki 18 luku 21 §", "2004/1224"),
        ("yleisestä asumistuesta annetun lain 16 §", "2014/938"),
        ("toimeentulotukilain 9 §", "1997/1412"),
        ("MYEL 10 §", "2006/1280"),
        # An act outside the table resolves by its statute number: number/year.
        ("Laki vuoden 2025 tuloveroasteikosta (701/2024) 1 §", "2024/701"),
        ("2024/701", "2024/701"),
    ],
)
def test_resolver_maps_citations_to_the_finlex_id(citation, expected):
    refs = FiResolver().resolve(CitationRef(jurisdiction="FI", citation=citation), date(2025, 6, 30))
    assert len(refs) == 1
    assert refs[0].source_id == expected
    assert refs[0].source_code == "FI-FINLEX"
    assert refs[0].source_type == "instrument"
    assert refs[0].metadata["as_of"] == "2025-06-30"


def test_resolver_rejects_an_act_it_cannot_name():
    with pytest.raises(ValueError, match="Unknown FI act"):
        FiResolver().resolve(CitationRef(jurisdiction="FI", citation="perintökaari 3 luku 1 §"), date(2025, 1, 1))


def test_canary_facts_cover_every_system_year():
    facts = canary_facts()
    for year in (2022, 2023, 2024, 2025):
        assert any(fact.assert_latest_start_gte == date(year, 1, 1) for fact in facts), year
    assert any(fact.citation == "TVL 106 §" and fact.assert_latest_start_gte >= date(2026, 1, 1) for fact in facts)
    # The 2025 fact names the unit the fixture above parses into.
    cited = {fact.citation for fact in facts}
    assert "Laki vuoden 2025 tuloveroasteikosta (701/2024) 1 §" in cited
    assert FiAdapter().canary_facts() == facts
