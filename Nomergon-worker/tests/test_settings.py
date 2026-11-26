"""The .env re-read while the worker runs: what follows the file, what does not."""

from __future__ import annotations

import os
from pathlib import Path

from nomergon import runner, worker
from nomergon.config import WorkerConfig
from nomergon.settings import SettingsFile, restart_only

ENV_FILE = """\
WORKFLOW_MODEL=jrc/gpt-6.1-sol
WORKER_MODELS=jrc/qwen3.8-27b-fp8
JRC_LLM_BASE_URL=https://gateway.invalid/v1
PHOENIX_COLLECTOR_ENDPOINT=http://localhost:6006
WORKER_CONCURRENCY=3
OLD_SETTING=gone-soon
"""

#: What the container started with: env_file, then the compose `environment:` on top.
STARTED_WITH = {
    "WORKFLOW_MODEL": "jrc/gpt-6.1-sol",
    "WORKER_MODELS": "jrc/qwen3.8-27b-fp8",
    "JRC_LLM_BASE_URL": "https://gateway.invalid/v1",
    "PHOENIX_COLLECTOR_ENDPOINT": "http://phoenix:6006",
    "WORKER_CONCURRENCY": "3",
    "OLD_SETTING": "gone-soon",
    "PATH": "/usr/bin",
}


def _write(path: Path, text: str) -> None:
    """Edit in place, as an editor does; and move the clock so the change is seen."""
    with path.open("w") as fh:
        fh.write(text)
    stat = path.stat()
    os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns + 1_000_000_000))


def _settings(tmp_path: Path) -> tuple[Path, SettingsFile]:
    path = tmp_path / ".env"
    _write(path, ENV_FILE)
    return path, SettingsFile(path, STARTED_WITH)


def test_a_key_added_to_the_file_reaches_the_next_job(tmp_path: Path) -> None:
    path, settings = _settings(tmp_path)
    assert settings.apply(STARTED_WITH)["WORKER_MODELS"] == "jrc/qwen3.8-27b-fp8"
    _write(path, ENV_FILE + "ANTHROPIC_API_KEY=sk-test\nWORKER_MODELS=anthropic/claude-haiku-5-5\n")
    env = settings.apply(STARTED_WITH)
    assert env["ANTHROPIC_API_KEY"] == "sk-test"
    assert env["WORKER_MODELS"] == "anthropic/claude-haiku-5-5"


def test_the_containers_own_settings_keep_winning(tmp_path: Path) -> None:
    """compose points Phoenix at the `phoenix` service; .env says localhost."""
    path, settings = _settings(tmp_path)
    _write(path, ENV_FILE.replace("6006", "6007"))
    assert settings.apply(STARTED_WITH)["PHOENIX_COLLECTOR_ENDPOINT"] == "http://phoenix:6006"


def test_a_setting_of_the_worker_process_waits_for_a_restart(tmp_path: Path) -> None:
    path, settings = _settings(tmp_path)
    _write(path, ENV_FILE.replace("WORKER_CONCURRENCY=3", "WORKER_CONCURRENCY=6"))
    assert settings.apply(STARTED_WITH)["WORKER_CONCURRENCY"] == "3"
    assert restart_only("WORKER_DOCUMENT_DIR") and restart_only("WORKFLOW_DATABASE_URL")
    assert not restart_only("WORKER_MODELS") and not restart_only("ANTHROPIC_API_KEY")


def test_a_key_removed_from_the_file_is_gone_for_the_next_job(tmp_path: Path) -> None:
    path, settings = _settings(tmp_path)
    _write(path, ENV_FILE.replace("OLD_SETTING=gone-soon\n", ""))
    env = settings.apply(STARTED_WITH)
    assert "OLD_SETTING" not in env and env["PATH"] == "/usr/bin"


def test_an_unchanged_file_is_not_re_read(tmp_path: Path) -> None:
    path, settings = _settings(tmp_path)
    assert settings.refresh() is False
    _write(path, ENV_FILE)  # touched, same content
    assert settings.refresh() is False


def test_the_job_environment_follows_the_file(tmp_path: Path, monkeypatch) -> None:
    path, settings = _settings(tmp_path)
    monkeypatch.setattr(os, "environ", dict(STARTED_WITH))
    cfg = WorkerConfig(repo_root=tmp_path, models=["jrc/gpt-6.1-sol"], settings=settings)
    _write(path, ENV_FILE + "EVAL_CRITIQUE_MODEL=jrc/gpt-6.1-sol\n")
    env = runner.job_environment(cfg, 7)
    assert env["EVAL_CRITIQUE_MODEL"] == "jrc/gpt-6.1-sol"
    assert env["WORKER_JOB_ID"] == "7" and env["WORKFLOW_ENCODER"] == "db"


def test_the_pickers_get_the_new_models_without_a_restart(tmp_path: Path, monkeypatch) -> None:
    path, settings = _settings(tmp_path)
    monkeypatch.setattr(os, "environ", dict(STARTED_WITH))
    cfg = WorkerConfig(repo_root=tmp_path, models=["jrc/gpt-6.1-sol", "jrc/qwen3.8-27b-fp8"], settings=settings)
    published: list[list[str]] = []

    class Conn:
        closed = False

    monkeypatch.setattr(worker.db, "publish_models", lambda conn, wid, models, emb: published.append(list(models)))
    assert worker._follow_settings(cfg, Conn()) is not None and published == []
    _write(
        path, ENV_FILE.replace("WORKER_MODELS=jrc/qwen3.8-27b-fp8", "WORKER_MODELS=jrc/qwen3.8-27b-fp8,mock/extractor")
    )
    worker._follow_settings(cfg, Conn())
    assert published == [["jrc/gpt-6.1-sol", "jrc/qwen3.8-27b-fp8", "mock/extractor"]]
    assert cfg.models == published[-1]
