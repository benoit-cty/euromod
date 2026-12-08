"""Normattiva's article HTML as lines of text.

The open-data API returns an article as ``articoloHtml``: a ``bodyTesto`` div
with one block per comma, per lettered point and per table row, the words an
amendment inserted wrapped in ``<div class="ins-akn">((…))</div>``, and the
update notes («AGGIORNAMENTO (229)») after the text. `render_article` flattens
it and remembers where each comma and the notes start, which is what the
parser needs to cut a paged article into its commi.

Pure functions: no network, no database. See
``Nomotheca-RAG/Italy_sources_analysis.md`` §3 for a payload.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from html.parser import HTMLParser

from nomotheca_ingest.core.text import pipe_rows

# Normattiva serves an article of more than 100 commi (a budget law's article 1
# has 900) in pages of 100. Such an article is loaded one unit per comma, which
# is how it is cited («art. 1, comma 4»).
PAGE_COMMI = 100

# Blocks that are not the article: the act's preamble (attached to its first
# article), the Gazzetta's reading notes («N O T E … al solo fine di facilitare
# la lettura») and the dashed rule above the update notes.
_DROPPED_CLASSES = ("preamble-", "formula-introduttiva", "note-akn", "art_aggiornamento_separator-akn")
_DROPPED_TAGS = frozenset({"citations", "recitals", "script", "style"})
_BLOCK_TAGS = frozenset({"div", "p", "h1", "h2", "h3", "h4", "h5", "h6", "li", "ul", "ol", "pre", "table", "tr"})
_VOID_TAGS = frozenset({"br", "hr", "img", "input", "meta", "link", "col"})
_UPDATE_TITLE = re.compile(r"^AGGIORNAMENTO\s*\((\d+)\)")
_COMMA_LABEL = re.compile(r"^\(*\s*(\d+(?:-[a-z]+(?:\.\d+)?)?)\s*\.")


_ARTICLE_LINE = re.compile(r"art\.\s*\d+(?:[\s-]*[a-z]+)?\.?", re.IGNORECASE)


@dataclass(slots=True)
class Rendered:
    """An article as lines of text, with where its commi and update notes start."""

    lines: list[str] = field(default_factory=list)
    #: (comma label, index of its first line), in the article's order.
    comma_starts: list[tuple[str, int]] = field(default_factory=list)
    #: Index of the first line of the «AGGIORNAMENTO (n)» notes, if any.
    notes_start: int | None = None
    repeal_marked: bool = False

    def text(self) -> str:
        return "\n".join(self.lines).strip()

    def commi(self) -> list[str]:
        return [label for label, _ in self.comma_starts]

    def is_article(self) -> bool:
        """True when the text opens on an article number, a line of its own («ART. 11»).

        Not always the first line: the first article of an annexed code comes
        after the code's title («TESTO UNICO DELLE IMPOSTE SUI REDDITI»), the
        first of a chapter after the chapter's heading.
        """
        return any(_ARTICLE_LINE.fullmatch(line) for line in self.lines[:8])

    def is_paged(self) -> bool:
        """True when the article reaches comma 100: Normattiva pages it."""
        return str(PAGE_COMMI) in self.commi()

    def is_repealed(self) -> bool:
        body = self.lines[1 : self.notes_start] if self.notes_start is not None else self.lines[1:]
        return self.repeal_marked or is_repeal_stub(" ".join(body))

    def comma_text(self, label: str) -> str:
        """One comma's lines, followed by the update notes it refers to."""
        body_end = self.notes_start if self.notes_start is not None else len(self.lines)
        for position, (held, first) in enumerate(self.comma_starts):
            if held != label:
                continue
            last = self.comma_starts[position + 1][1] if position + 1 < len(self.comma_starts) else body_end
            lines = self.lines[first : min(last, body_end)]
            referred = set(re.findall(r"\((\d+)\)", " ".join(lines)))
            for number, note in self._notes():
                if number in referred:
                    lines = [*lines, *note]
            return "\n".join(lines).strip()
        return ""

    def _notes(self) -> list[tuple[str, list[str]]]:
        """The update notes, as (number, lines)."""
        if self.notes_start is None:
            return []
        notes: list[tuple[str, list[str]]] = []
        for line in self.lines[self.notes_start :]:
            title = _UPDATE_TITLE.match(line)
            if title:
                notes.append((title.group(1), [line]))
            elif notes:
                notes[-1][1].append(line)
        return notes


def is_repeal_stub(text: str) -> bool:
    """«ARTICOLO ABROGATO DAL D.LGS. 12 DICEMBRE 2003, N. 344»: capitals only, and says so."""
    letters = [char for char in text if char.isalpha()]
    if not letters or sum(char.isupper() for char in letters) < 0.9 * len(letters):
        return False
    return bool(re.search(r"ABROGAT|SOPPRESS", text))


class _ArticleHtml(HTMLParser):
    """Flatten the API's ``articoloHtml`` into lines.

    One line per comma, per lettered point and per table row, so a rate stays
    on the line of its bracket. ``<div class="ins-akn">`` is inline despite the
    tag: it wraps the words an amendment inserted, in mid-sentence.
    """

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.out = Rendered()
        self._buffer: list[str] = []
        self._stack: list[tuple[str, bool, bool]] = []  # (tag, dropped, inline)
        self._dropped = 0
        self._rows: list[list[str]] | None = None
        self._cell: list[str] | None = None
        self._comma: list[str] | None = None
        self._pending_comma: str | None = None
        self._pre = 0

    # -- structure ---------------------------------------------------------

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        classes = dict(attrs).get("class") or ""
        if tag in _VOID_TAGS:
            if tag == "br" and not self._dropped:
                self._break()
            return
        dropped = tag in _DROPPED_TAGS or any(name in classes for name in _DROPPED_CLASSES)
        inline = tag == "div" and "ins-akn" in classes
        self._stack.append((tag, dropped, inline))
        if dropped:
            self._dropped += 1
        if self._dropped:
            return
        if "art_abrogato-akn" in classes:
            self.out.repeal_marked = True
        if tag == "table":
            self._flush()
            self._rows = []
        elif tag == "tr" and self._rows is not None:
            self._rows.append([])
        elif tag in {"td", "th"} and self._rows is not None:
            self._cell = []
        elif tag == "pre":
            self._flush()
            self._pre += 1
        elif tag in _BLOCK_TAGS and not inline:
            self._flush()
        if "art_aggiornamento-akn" in classes and self.out.notes_start is None:
            self.out.notes_start = len(self.out.lines)
        if "comma-num-akn" in classes:
            self._flush()
            self._comma = []

    def handle_endtag(self, tag: str) -> None:
        if tag in _VOID_TAGS or not any(held == tag for held, _, _ in self._stack):
            return
        inline = False
        while self._stack:
            held, dropped, inline = self._stack.pop()
            if dropped:
                self._dropped -= 1
            if held == tag:
                break
        if self._dropped or inline:
            return
        if tag == "span" and self._comma is not None:
            number = squash("".join(self._comma))
            self._comma = None
            found = _COMMA_LABEL.match(number)
            if found:
                self._pending_comma = found.group(1)
            self._buffer.append(number + " ")
        elif tag in {"td", "th"} and self._cell is not None:
            if self._rows:
                self._rows[-1].append(squash("".join(self._cell)))
            self._cell = None
        elif tag == "table" and self._rows is not None:
            rows, self._rows = self._rows, None
            self.out.lines.extend(unmark(line) for line in pipe_rows(rows))
        elif tag == "pre":
            self._flush()
            self._pre = max(self._pre - 1, 0)
        elif tag in _BLOCK_TAGS:
            self._flush()

    def handle_data(self, data: str) -> None:
        if self._dropped:
            return
        if self._comma is not None:
            self._comma.append(data)
        elif self._cell is not None:
            self._cell.append(data)
        elif self._rows is not None:
            return  # whitespace between rows
        elif self._pre:
            # Preformatted text (old tables drawn with +---+ and |): line by line.
            pieces = data.split("\n")
            for piece in pieces[:-1]:
                self._buffer.append(piece)
                self._flush(keep_spacing=True)
            self._buffer.append(pieces[-1])
        else:
            self._buffer.append(data)

    def close(self) -> None:
        super().close()
        self._flush()

    # -- lines -------------------------------------------------------------

    def _break(self) -> None:
        if self._cell is not None:
            self._cell.append(" ")
        elif self._comma is None:
            self._flush()

    def _flush(self, *, keep_spacing: bool = False) -> None:
        raw = "".join(self._buffer)
        self._buffer = []
        line = raw.rstrip() if keep_spacing else squash(raw)
        line = unmark(line)
        if not line.strip():
            return
        if self._pending_comma is not None:
            self.out.comma_starts.append((self._pending_comma, len(self.out.lines)))
            self._pending_comma = None
        self.out.lines.append(line)


def render_article(article_html: str) -> Rendered:
    """Render one ``articoloHtml`` as text lines (pure)."""
    parser = _ArticleHtml()
    parser.feed(article_html)
    parser.close()
    rendered = parser.out
    # «Art. 11» and its heading on one line: «Art. 11 (Determinazione dell'imposta)».
    if len(rendered.lines) > 1 and re.fullmatch(r"Art\.\s*\S+(?:\s\S+)?", rendered.lines[0]):
        second = rendered.lines[1]
        first_comma = rendered.comma_starts[0][1] if rendered.comma_starts else None
        heading_like = first_comma != 1 and rendered.notes_start != 1 and len(second) <= 300
        if heading_like and not _COMMA_LABEL.match(second) and (first_comma is not None or second.startswith("(")):
            rendered.lines[0:2] = [f"{rendered.lines[0]} {second}"]
            rendered.comma_starts = [(label, index - 1) for label, index in rendered.comma_starts]
            if rendered.notes_start is not None:
                rendered.notes_start -= 1
    return rendered


_NOTE_MARK = re.compile(r"\(\(\s*(\d+)\s*\)\)")
_CLOSE_BEFORE_PUNCTUATION = re.compile(r"\s*\)\)\s*(?=[,;.:])")
_CLOSE = re.compile(r"\s*\)\)")
_OPEN = re.compile(r"\(\(\s*")


def unmark(line: str) -> str:
    """Remove Normattiva's ``((…))`` amendment markers from a line.

    ``oltre 28.000 euro e fino a 50.000 euro, ((33 per cento)) ;`` becomes
    ``oltre 28.000 euro e fino a 50.000 euro, 33 per cento;`` — the sentence as
    the law reads. A marked note reference keeps its own parentheses:
    ``((4))`` is «(4)».
    """
    if "((" not in line and "))" not in line:
        return line
    line = _NOTE_MARK.sub(r"(\1)", line)
    line = _CLOSE_BEFORE_PUNCTUATION.sub("", line)
    line = _CLOSE.sub("", line)
    line = _OPEN.sub("", line)
    return re.sub(r"[ \t]{2,}", " ", line).strip()


def squash(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("\xa0", " ")).strip()


def strip_tags(markup: str) -> str:
    return re.sub(r"<[^>]+>", " ", markup)
