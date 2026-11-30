"""Concurrent translation: LLM calls in threads, every database write from the caller's thread (no DB needed)."""

from __future__ import annotations

import threading
import time
import uuid

from nomotheca_ingest.core import translate


class _Conn:
    def __init__(self) -> None:
        self.commits = 0
        self.rollbacks = 0

    def commit(self) -> None:
        self.commits += 1

    def rollback(self) -> None:
        self.rollbacks += 1


class _Backend:
    engine = "test/slow"

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.in_flight = 0
        self.peak = 0

    def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        with self.lock:
            self.in_flight += 1
            self.peak = max(self.peak, self.in_flight)
        time.sleep(0.05)
        with self.lock:
            self.in_flight -= 1
        if text == "boom":
            raise RuntimeError("provider down")
        return text.upper()


def _source(content: str) -> translate.TextForTranslation:
    return translate.TextForTranslation(
        id=uuid.uuid4(),
        version_id=uuid.uuid4(),
        lang="et",
        content=content,
        content_hash="h",
        citation=f"§ {content}",
        title={"et": "Seadus"},
        valid_from=None,
    )


def test_texts_are_translated_in_parallel_and_stored_from_one_thread(monkeypatch):
    sources = [_source(f"tekst {n}") for n in range(12)] + [_source("boom")]
    stored: list[tuple[str, str]] = []
    writer_threads: set[int] = set()

    def fake_store(conn, source, translated, *, target_lang, engine):
        writer_threads.add(threading.get_ident())
        stored.append((source.content, translated))

    monkeypatch.setattr(translate, "iter_texts_needing_translation", lambda conn, **_: iter(sources))
    monkeypatch.setattr(translate, "store_translation", fake_store)
    backend, conn = _Backend(), _Conn()

    stats = translate.build_translations(conn, backend, concurrency=4)

    assert stats.scanned == 13 and stats.done == 12 and stats.failed == 1
    assert sorted(stored) == sorted((s.content, s.content.upper()) for s in sources[:12])
    assert writer_threads == {threading.get_ident()}
    assert conn.commits == 12
    assert 1 < backend.peak <= 4


def test_concurrency_one_is_the_sequential_run(monkeypatch):
    sources = [_source(f"tekst {n}") for n in range(3)]
    monkeypatch.setattr(translate, "iter_texts_needing_translation", lambda conn, **_: iter(sources))
    monkeypatch.setattr(translate, "store_translation", lambda *a, **k: None)
    backend = _Backend()

    stats = translate.build_translations(_Conn(), backend)

    assert stats.done == 3 and backend.peak == 1
