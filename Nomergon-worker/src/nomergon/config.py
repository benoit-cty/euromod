"""Environment-driven configuration for the worker.

Every knob is an env var with a ``WORKER_`` prefix; ``.env`` is read from the
repo root only — the one config file, the same one the packages read and the
container gets through ``env_file`` — so the worker runs the same on the host.
"""

from __future__ import annotations

import os
import socket
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from nomoscope_workflow.config import DEFAULT_DATABASE_URL

from .settings import SettingsFile, apply_overrides

BGE_M3_MODEL = "BAAI/bge-m3"
EMBEDDING_MODEL_NAME = "bge-m3"

# Sub-project directories, relative to the repo root.
INGEST_SUBDIR = Path("Nomotheca-RAG") / "ingest"
PIPELINE_SUBDIR = Path("Nomoscope-agentic-workflow") / "pipeline"
EVAL_SUBDIR = Path("Nomokrisis-evaluation_pipeline")
WORKER_SUBDIR = Path("Nomergon-worker")


def find_repo_root(start: Path | None = None) -> Path:
    """Locate the euromod checkout: ``NOMOS_REPO_ROOT`` or the ancestor holding ``Nomergon-worker/``.

    Walking up from this file works for an editable install (the source tree
    lives under ``Nomergon-worker/src``); the env override is for a wheel
    install or a container where the checkout lives elsewhere.
    """
    override = os.environ.get("NOMOS_REPO_ROOT")
    if override:
        return Path(override).resolve()
    here = (start or Path(__file__)).resolve()
    for ancestor in here.parents:
        if (ancestor / WORKER_SUBDIR / "pyproject.toml").is_file():
            return ancestor
    msg = "could not locate the euromod repo root (set NOMOS_REPO_ROOT)"
    raise RuntimeError(msg)


def redact_url(url: str) -> str:
    """A database URL with its password hidden, for logs and messages."""
    if "://" not in url or "@" not in url:
        return url
    scheme, rest = url.split("://", 1)
    credentials, host = rest.rsplit("@", 1)
    return f"{scheme}://{credentials.split(':', 1)[0]}:***@{host}"


def _env(name: str, default: str) -> str:
    return os.environ.get(name, default)


def _float_env(name: str, default: float) -> float:
    return float(_env(name, str(default)))


def _int_env(name: str, default: int) -> int:
    return int(_env(name, str(default)))


@dataclass(slots=True)
class WorkerConfig:
    """All runtime knobs of one worker process."""

    repo_root: Path
    database_url: str = DEFAULT_DATABASE_URL
    #: Provider-prefixed LLM names this worker publishes; the first is the
    #: default (WORKFLOW_MODEL, see ``published_models``).
    models: list[str] = field(default_factory=list)
    embedding_model_path: str = BGE_M3_MODEL
    poll_seconds: float = 1.0
    #: Subprocess jobs run at once (the encode lane comes on top).
    concurrency: int = 3
    encode_poll_seconds: float = 0.05
    heartbeat_seconds: float = 10.0
    stale_seconds: float = 60.0
    event_retention_days: int = 30
    worker_id: str = ""
    #: The one directory an ``ingest`` job may read a contributed file from
    #: (WORKER_DOCUMENT_DIR); unset, a document source must be an http(s) URL.
    document_dir: Path | None = None
    #: The repo-root .env re-read for every job (`settings.SettingsFile`); None in tests.
    settings: SettingsFile | None = None
    #: The LLM settings changed from the apps (ops.llm_settings), laid over the .env for
    #: every job (`settings.apply_overrides`); the serve loop re-reads them every poll.
    overrides: dict[str, str] = field(default_factory=dict)
    #: What was last published (models, their problems, the settings document); None
    #: until the first publish.
    published: tuple[Any, ...] | None = None

    @property
    def default_model(self) -> str | None:
        """The LLM a job runs on when its payload names none."""
        return self.models[0] if self.models else None

    @property
    def ingest_dir(self) -> Path:
        return self.repo_root / INGEST_SUBDIR

    @property
    def pipeline_dir(self) -> Path:
        return self.repo_root / PIPELINE_SUBDIR

    @property
    def eval_dir(self) -> Path:
        return self.repo_root / EVAL_SUBDIR


def default_worker_id() -> str:
    return f"{socket.gethostname()}-{os.getpid()}"


def default_embedding_model_path(repo_root: Path) -> str:
    """The local BGE-M3 checkout when the ingest package holds one, else the Hub id."""
    local = repo_root / INGEST_SUBDIR / "models" / "bge-m3"
    if (local / "config.json").is_file():
        return str(local)
    return BGE_M3_MODEL


def published_models(workflow_model: str, worker_models: str) -> list[str]:
    """What the pickers offer: WORKFLOW_MODEL first (the default), then WORKER_MODELS.

    One place names the default model — WORKFLOW_MODEL in the root .env — and
    the worker can never publish a list that leaves it out.
    """
    names = [workflow_model.strip()] + [n.strip() for n in worker_models.split(",")]
    return list(dict.fromkeys(n for n in names if n))


def models_from(env: Mapping[str, str]) -> list[str]:
    """The models to publish, from an environment (WORKFLOW_MODEL first, then WORKER_MODELS)."""
    return published_models(env.get("WORKFLOW_MODEL", "mock/extractor"), env.get("WORKER_MODELS", ""))


def job_settings(cfg: WorkerConfig, environ: Mapping[str, str]) -> tuple[dict[str, str], dict[str, str]]:
    """The settings a job starts with: `environ`, then the .env as it is now, then the
    LLM settings changed from the apps; and the app settings ignored, with why."""
    env = cfg.settings.apply(environ) if cfg.settings is not None else dict(environ)
    return apply_overrides(env, cfg.overrides)


def load_config(repo_root: Path | None = None, *, watch_settings: bool = False) -> WorkerConfig:
    """Build the config from ``.env`` files and the process environment.

    ``watch_settings``: keep the .env to re-read it for every job (`nomergon serve`).
    """
    root = repo_root or find_repo_root()
    load_dotenv(root / ".env")
    # After load_dotenv: a key it filled in agrees with the file and follows it.
    settings = SettingsFile(root / ".env") if watch_settings else None

    database_url = _env("WORKER_DATABASE_URL", "") or _env("WORKFLOW_DATABASE_URL", DEFAULT_DATABASE_URL)
    models = models_from(os.environ)
    return WorkerConfig(
        repo_root=root,
        database_url=database_url,
        models=models,
        embedding_model_path=_env("WORKER_EMBEDDING_MODEL_PATH", "") or default_embedding_model_path(root),
        poll_seconds=_float_env("WORKER_POLL_SECONDS", 1.0),
        concurrency=max(1, _int_env("WORKER_CONCURRENCY", 3)),
        encode_poll_seconds=_float_env("WORKER_ENCODE_POLL_SECONDS", 0.05),
        heartbeat_seconds=_float_env("WORKER_HEARTBEAT_SECONDS", 10.0),
        stale_seconds=_float_env("WORKER_STALE_SECONDS", 60.0),
        event_retention_days=_int_env("WORKER_EVENT_RETENTION_DAYS", 30),
        worker_id=_env("WORKER_ID", "") or default_worker_id(),
        document_dir=Path(_env("WORKER_DOCUMENT_DIR", "")) if _env("WORKER_DOCUMENT_DIR", "") else None,
        settings=settings,
    )
