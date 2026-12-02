"""The extracts the critic reads: the ones the proposal's three checks can turn on.

The critic is handed a proposal and judges three things about it — the quote
states the value, the dates fit, the value is sane. Until agent 0.10.0 it was
handed every retrieved chunk to do so, the same 30–35 k tokens the proposer
had just read, of which it needs a fraction: on the runs of 1–25 Nov 2026 the
critic cost 240 M prompt tokens over 7 074 calls. With
`WORKFLOW_CRITIQUE_FOCUS` on, it reads the chunks below and no others.

Nothing here weakens a check: the mechanical ones (verbatim quote, operands,
dates, later amendments) run on the full retrieval before the critic is
called, and the state keeps every hit for the retry and for the reviewer.
"""

from __future__ import annotations

import re
from collections.abc import Sequence

from .heldvalue import figure_pattern
from .schema import ProposalDraft, RetrievalHit

#: Ranked hits kept whatever they say, best first: what the search itself
#: thought closest to the parameter, so the critic sees what else was on offer.
CONTEXT_RANKED = 3

#: In the list because a check may turn on them: a version entering into force
#: later in the system year (dates), a later text amending the quoted section
#: or a retrieved one (SUPERSEDED AMENDMENT), a sibling chunk of an article
#: (the applicability clause of an income-year proposal).
_GUARDS = frozenset({"later_in_year", "later_amendment", "amending", "sibling"})
_RANKED = frozenset({"hybrid", "fts", "vector"})


def _act(hit: RetrievalHit) -> str | None:
    """The act a chunk belongs to: its header's first level, else its citation's head."""
    if hit.context_header:
        return hit.context_header.split(" > ")[0].strip() or None
    if hit.citation and "," in hit.citation:
        return hit.citation.rsplit(",", 1)[0].strip() or None
    return None


def proposal_figures(draft: ProposalDraft, unit: str | None) -> list[str]:
    """Regexes for the figures a proposal puts forward: its value, its bands, its operands."""
    numbers: list[float] = []
    if draft.value_scalar is not None:
        numbers.append(draft.value_scalar * 100 if unit == "/1" else draft.value_scalar)
    for bracket in draft.value_brackets or []:
        numbers += [n for n in (bracket.threshold, bracket.amount) if n is not None]
        if bracket.rate is not None:
            numbers.append(bracket.rate * 100)
    numbers += [operand.value for operand in draft.operands]
    return [pattern for pattern in dict.fromkeys(map(figure_pattern, numbers)) if pattern]


def critique_hits(
    draft: ProposalDraft,
    hits: list[RetrievalHit],
    unit: str | None = None,
    held_patterns: Sequence[str] = (),
    context_ranked: int = CONTEXT_RANKED,
) -> list[RetrievalHit]:
    """The hits a critique of `draft` is shown, in their original order.

    Kept:
      * the chunks the proposal cites, main quote and operands;
      * every chunk of the acts they belong to — the other portions and
        versions of the cited article, and the articles it sends the reader to
        (R. 531-1 → R. 522-2 are one code; AGIRC-ARRCO art. 36 next to art. 35);
      * the hits added to guard a check (`_GUARDS`);
      * any chunk stating a figure of the proposal or a figure EUROMOD holds:
        the competing sources of the same value — the consolidated article
        beside an amending provision, last year's text beside this year's;
      * the `context_ranked` best-ranked hits of the search.

    Dropped: the rest — ranked hits and located articles of other acts that
    state none of those figures. A proposal that cites nothing among the hits
    (the mechanical check has then refused it) is returned everything.
    """
    cited_ids = {draft.citation_chunk_id, *(operand.citation_chunk_id for operand in draft.operands)} - {None}
    cited = [hit for hit in hits if hit.chunk_id in cited_ids]
    if not cited:
        return hits
    acts = {act for act in map(_act, cited) if act}
    citations = {hit.citation for hit in cited if hit.citation}
    figures = [re.compile(pattern) for pattern in (*proposal_figures(draft, unit), *held_patterns)]
    best = [hit.chunk_id for hit in hits if hit.method in _RANKED][:context_ranked]

    def kept(hit: RetrievalHit) -> bool:
        return (
            hit.chunk_id in cited_ids
            or hit.chunk_id in best
            or hit.method in _GUARDS
            or (hit.citation in citations)
            or (_act(hit) in acts)
            or any(figure.search(hit.content or "") for figure in figures)
        )

    return [hit for hit in hits if kept(hit)]
