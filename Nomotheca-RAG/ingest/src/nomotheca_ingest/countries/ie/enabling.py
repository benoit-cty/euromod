"""What an Irish statutory instrument says about itself: its maker, its parent Act, its provisions' name.

ADR 0007. Three facts the S.I.'s own text states and the store used to drop:

- **Who made it** decides its norm level: «The Government … hereby make» is a
  government regulation, «I, …, Minister for Social Protection, … hereby make»
  (most welfare, PRSI and HAP regulations) a ministerial order.
- **The parent Act**: «in exercise of the powers conferred on me by sections 4
  and 290 of the Social Welfare Consolidation Act 2005 (No. 26 of 2005)». Each
  Act named with its number becomes an `implements` relation to that Act, with
  the sections it names; «(as amended by section 13 of the … Act 2010 …)» and
  «(as adapted by …)» name amenders, not parents, and are left out.
- **What its provisions are called**: the social welfare regulations number
  articles («In this article», 52 times in S.I. No. 142 of 2007), the USC
  regulations regulations, Rules rules. Read from the S.I.'s own text
  (`provision_term`), else from its title.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from nomotheca_ingest.core.ir import NormLevel

#: Where the enabling clause starts and ends.
_IN_EXERCISE = re.compile(r",?\s*in (?:the )?exercise of (?:the |all )?(?:the )?powers?\b", re.IGNORECASE)
_POWERS = re.compile(
    r"in (?:the )?exercise of (?:the |all )?(?:the )?powers?\s+(?:conferred|vested)(?:\s+(?:on|in|upon)\s+.{1,160}?)?"
    r"\s+(?:by|under)\s+(?P<powers>.+?)(?:\bhereby\b|$)",
    re.DOTALL | re.IGNORECASE,
)
#: «… Act 2005 (No. 26 of 2005)», or «… Act, 1993» alone: an Act, with its number when stated.
_ACT = re.compile(
    r"(?<![\w’'\-])(?P<title>[A-Z][A-Za-z’'\-]*(?:\s+(?:\([A-Za-z0-9 .,’'\-]+\)|[A-Za-z’'\-]+))*?\s+Act,?\s+(?P<titled>\d{4}))\b"
    r"(?:\s*\(No\.\s*(?P<no>\d{1,3})\s+of\s+(?P<year>\d{4})\))?"
)
#: «sections 4 and 290», «section 5(1)(a)», «sections 4, 241, 290».
_SECTIONS = re.compile(r"\bsections?\s+((?:\d{1,4}[A-Z]{0,3}(?:\([^)]*\))*(?:\s*,\s*|\s+and\s+|\s+or\s+|\s+to\s+)?)+)")
_NUMBER = re.compile(r"(\d{1,4}[A-Z]{0,3})(?:\([^)]*\))*")
_AS_CLAUSE = re.compile(
    r"\(\s*(?:as\s+|all\s+|each\s+as\s+|both\s+as\s+)?(?:amended|adapted|inserted|substituted|applied|extended)\b",
    re.IGNORECASE,
)

#: The provision terms an S.I. uses, and how they are cited.
PROVISION_ABBREVIATION = {"regulation": "reg.", "article": "art.", "rule": "r.", "paragraph": "para.", "clause": "cl."}
_SELF_REFERENCE = re.compile(r"\bthis (regulation|article|rule|paragraph|clause)\b", re.IGNORECASE)
#: «article 91», «in Regulation 5»: weaker evidence; not «article 90 of the Principal Regulations»,
#: nor «Regulations 2007» (a year: three digits at most, possessive so nothing backtracks past the lookahead).
_PROVISION_REFERENCE = re.compile(
    r"\b(regulation|article|rule|paragraph|clause)s?\s+\d{1,3}+(?!\d)[A-Za-z]?+(?:\([^)]*\))*+(?!\s+(?:of|to)\s+the\b)",
    re.IGNORECASE,
)
#: «Regulation 3 of these Regulations», «article 2 of this Order»: a provision named as the S.I.'s own.
_OWN_REFERENCE = re.compile(
    r"\b(regulation|article|rule|paragraph|clause)s?\s+\d{1,3}+(?!\d)[A-Za-z]?+(?:\([^)]*\))*+\s+of\s+(?:these|this)\b",
    re.IGNORECASE,
)


@dataclass
class Enabling:
    """The parent Act and provisions an S.I. names as the source of its power.

    `national_id` when the S.I. states the Act's number somewhere; otherwise
    the Act is known by its title alone, which the loader looks up.
    """

    act: str
    national_id: str | None
    provisions: list[str] = field(default_factory=list)


def _title_key(title: str) -> str:
    return " ".join(re.sub(r"[,.]", "", title).lower().split())


#: «Part I of the First Schedule to the …», «Chapter 3 of Part 2 of the …»: where in the Act, not its title.
_LOCATION = re.compile(
    r"^(?:(?:the\s+)?(?:(?:First|Second|Third|Fourth|Fifth|Sixth|Seventh|Eighth|Ninth|Tenth)\s+)?"
    r"(?:Parts?|Chapters?|Schedules?|Paragraphs?|Articles?|Sections?)\b\s*[IVXLC\d]*[A-Z]?\s+(?:of|to)\s+the\s+)+"
)
#: Text the S.I. inserts into another instrument speaks in that instrument's terms.
_QUOTED = re.compile(r"“[^”]*”", re.DOTALL)


def maker(enacting: str) -> str | None:
    """Who made the S.I.: the words before «in exercise of the powers», as an office.

    «I, HEATHER HUMPHREYS, Minister for Social Protection» is the Minister for
    Social Protection; «WHEREAS …; NOW, I, …» keeps what follows «NOW»; a
    consultation («, having consulted …») is not the maker.
    """
    text = " ".join(enacting.split())
    cut = _IN_EXERCISE.search(text)
    if not cut:
        return None
    head = re.split(r";|\bNOW,?\s*(?:THEREFORE,?\s*)?", text[: cut.start()])[-1]
    head = re.split(
        r",\s*(?:having|after|with the consent|following|in accordance|on the)\b", head, flags=re.IGNORECASE
    )[0]
    head = re.sub(r"^I,\s*[^,]{2,80},\s*", "", head.strip())
    head = head.strip(" ,")
    return head if 2 < len(head) <= 160 else None


def norm_level(made_by: str | None) -> NormLevel:
    """The level the maker gives: the Government's orders and regulations sit above a Minister's."""
    if not made_by:
        return NormLevel.OTHER
    if re.search(r"\bthe Government\b", made_by, re.IGNORECASE) or made_by.lower().strip() == "government":
        return NormLevel.GOVERNMENT_REGULATION
    if re.search(r"\b(?:Minister|Commissioners?|Authority|Bank|Board|Executive|Agency)\b", made_by, re.IGNORECASE):
        return NormLevel.MINISTERIAL_ORDER
    return NormLevel.OTHER


def _without_as_clauses(text: str) -> str:
    """Drop «(as amended by …)», «(as adapted by …)», «(inserted by …)»: they name amenders, not parents."""
    out: list[str] = []
    i = 0
    while i < len(text):
        if text[i] == "(" and _AS_CLAUSE.match(text, i):
            depth = 0
            while i < len(text):
                depth += {"(": 1, ")": -1}.get(text[i], 0)
                i += 1
                if depth == 0:
                    break
            continue
        out.append(text[i])
        i += 1
    return "".join(out)


def enabling(enacting: str) -> list[Enabling]:
    """The Acts and their sections an S.I.'s enabling clause names.

    Each Act takes the sections named between the previous Act and it: «sections
    4 and 290 of the Social Welfare Consolidation Act 2005 (No. 26 of 2005)».
    An Act named twice is one parent, numbered if either mention is; a
    collective citation («the Social Welfare Acts 1993 to 2005») names no one
    Act and is left out.
    """
    found = _POWERS.search(" ".join(enacting.split()))
    if not found:
        return []
    # eISB prints «sections 14 and 14 A»: the letter belongs to the number.
    powers = re.sub(r"(?<=\d) (?=[A-Z]{1,3}[\s,);])", "", found.group("powers"))
    powers = _without_as_clauses(powers)
    parents: list[Enabling] = []
    previous_end = 0
    for act in _ACT.finditer(powers):
        segment = powers[previous_end : act.start()]
        previous_end = act.end()
        provisions = list(
            dict.fromkeys(
                n.group(1) for listed in _SECTIONS.finditer(segment) for n in _NUMBER.finditer(listed.group(1))
            )
        )
        title = _LOCATION.sub("", " ".join(act.group("title").split()))
        national_id = f"{act.group('year')}/act/{int(act.group('no'))}" if act.group("no") else None
        existing = next((p for p in parents if _title_key(p.act) == _title_key(title)), None)
        if existing:
            existing.provisions = list(dict.fromkeys([*existing.provisions, *provisions]))
            existing.national_id = existing.national_id or national_id
        else:
            parents.append(Enabling(act=title, national_id=national_id, provisions=provisions))
    return parents


_TITLE_TERMS = ((r"\bRegulations\b", "regulation"), (r"\bRules\b", "rule"), (r"\bScheme\b", "paragraph"))


def provision_term(provisions_text: str, title: str) -> str:
    """What the S.I. calls its provisions, from its own text, else from its title.

    Its own words weigh most («In this article», 52 times in S.I. No. 142 of
    2007; «Regulation 3 of these Regulations»). A bare reference («in article
    5») counts once: an amending S.I. is drafted by its principal's department
    and in its terms — S.I. No. 534 of 2024 says «In this article» of its own
    article 4, like the 1996 regulations it amends. A reference into another
    instrument («article 90 of the Principal Regulations») does not count, nor
    quoted text: an amending S.I. inserting «“89A. … this article …”» quotes
    the principal's words. With none of these, the title: Regulations number
    regulations, Rules rules, a Scheme paragraphs, an Order and the rest
    articles.
    """
    provisions_text = _QUOTED.sub(" ", provisions_text)
    counts: dict[str, int] = {}
    for pattern, weight in ((_SELF_REFERENCE, 3), (_OWN_REFERENCE, 3), (_PROVISION_REFERENCE, 1)):
        for found in pattern.finditer(provisions_text):
            counts[found.group(1).lower()] = counts.get(found.group(1).lower(), 0) + weight
    by_title = next((term for pattern, term in _TITLE_TERMS if re.search(pattern, title)), "article")
    if not counts:
        return by_title
    best = max(counts.values())
    leaders = [term for term, n in counts.items() if n == best]
    return by_title if by_title in leaders else leaders[0]
