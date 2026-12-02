"""Environment-driven configuration for the workflow pipeline."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

# Nomoscope-agentic-workflow/ directory (this file lives in pipeline/src/nomoscope_workflow/).
WORKFLOW_ROOT = Path(__file__).resolve().parents[3]


def _env(name: str, default: str) -> str:
    """Read an env var with a default."""
    return os.environ.get(name, default)


def _flag(name: str, default: bool = False) -> bool:
    """A boolean env var: true/1/yes/on, anything else (or unset and no default) is False."""
    value = os.environ.get(name)
    return default if value is None or not value.strip() else value.strip().lower() in {"1", "true", "yes", "on"}


from nomos_llm.env import DEFAULT_DATABASE_URL, load_env_file  # noqa: E402  (re-exported)

#: The in-SQL deterministic embedder of the seed demo corpus (seed.sql's
#: `placeholder_embedding`): queries are embedded in SQL, never by an encoder.
PLACEHOLDER_MODEL_ID = 99
#: The model the corpus is embedded with (BGE-M3, embedding_models.is_default).
DEFAULT_EMBEDDING_MODEL_ID = 1
#: The key-less, deterministic model every default falls back to.
DEFAULT_MODEL = "mock/extractor"


@dataclass(slots=True)
class WorkflowConfig:
    """All runtime knobs; every field has an env-var override."""

    database_url: str = ""
    model: str = ""
    critique_model: str = ""
    embedding_model_id: int = DEFAULT_EMBEDDING_MODEL_ID
    # 8 was too tight: the correct CGI art. 197 consolidation ranked #11 behind
    # amending finance-act articles that repeat the same fiscal vocabulary.
    retrieval_k: int = 15
    #: Tiered evidence, off at 0. With k > 0 the first proposal reads only the
    #: k best-ranked hits plus every hit retrieval added on purpose (a later
    #: version, an amending text, a located article…) and a one-line index of
    #: the ranked hits held back; unless that proposal survives the critique,
    #: the pipeline shows them all and starts again, exactly as with 0
    #: (`pipeline.narrow` / `pipeline.widen`). An experiment: compare runs with
    #: `nomokrisis-eval compare` before changing the default.
    first_pass_k: int = 0
    #: False (the default): a proposal the mechanical checks already refuse —
    #: a quote that is not in its chunk, an operand that fails, a date or a
    #: value out of range — is not sent to the critic. Its verdict is "fail"
    #: whatever the critic answers, and the call resends the whole evidence
    #: (14 % of the critic's calls and 16 % of its tokens on the runs of
    #: 1–25 Nov 2026). True asks the critic anyway, as before agent 0.10.0.
    critic_on_refused: bool = False
    #: Off by default. On, the critic reads only the extracts its three checks
    #: can turn on (`focus.critique_hits`) instead of the whole retrieval:
    #: about a third of the text. An experiment like `first_pass_k`.
    critique_focus: bool = False
    #: True (the default): a structured answer is read for what it says
    #: (`schema.LenientOutput`: `"null"` is no value, an unknown key is dropped)
    #: instead of being asked for again with the whole prompt. False restores the
    #: strict reading of agent 0.9.x, for a comparison run.
    lenient_output: bool = True
    phoenix_endpoint: str = ""
    phoenix_project: str = ""
    phoenix_database_url: str = ""  # phoenix DB in the same Postgres (impact reports)
    electricity_mix_zone: str = "EEE"  # EcoLogits zone; EEE = Europe, WOR = world
    tracing_enabled: bool = True
    scout: str = "off"  # off | llm | tavily | searxng — gap-fill source discovery on not_found
    tavily_api_key: str = ""
    #: A self-hosted SearXNG (the compose service `searxng`): web search with no
    #: key and no per-query cost, for the scout (`searxng` mode) and the RAG chat.
    searxng_url: str = ""
    scout_max_ingest: int = 2
    #: How many gap-fill rounds one parameter may run. Each round is
    #: scout -> ingest -> re-retrieve -> re-propose, and each is driven by what
    #: the previous round's proposal said it still lacked — so >1 lets the agent
    #: follow a chain of cross-references (the code article names an implementing
    #: order, which names another) instead of giving up after one hop. Each round
    #: costs an ingest + an embedding pass, hence the low default.
    scout_max_rounds: int = 2


#: The knobs that change what a run retrieves, shows the model or fetches —
#: what two evaluation runs of the same model, prompt and agent can differ by.
#: An evaluation run records them (eval.runs.workflow_settings) and a resumed
#: run takes them back from there, not from today's environment.
RUN_SETTINGS = (
    "retrieval_k",
    "first_pass_k",
    "critic_on_refused",
    "critique_focus",
    "lenient_output",
    "embedding_model_id",
    "scout",
    "scout_max_rounds",
    "scout_max_ingest",
)


def run_settings(cfg: WorkflowConfig) -> dict:
    """`RUN_SETTINGS` of a config, as recorded on an evaluation run."""
    return {name: getattr(cfg, name) for name in RUN_SETTINGS}


def apply_run_settings(cfg: WorkflowConfig, settings: dict | None) -> WorkflowConfig:
    """Put recorded settings back on a config; unknown or absent names are left alone."""
    for name in RUN_SETTINGS:
        if settings and settings.get(name) is not None:
            setattr(cfg, name, type(getattr(cfg, name))(settings[name]))
    return cfg


def load_config() -> WorkflowConfig:
    """Build the config from the repo-root .env (the one config file) and the process env.

    The process environment wins, so the worker's per-job switches and a
    container's env_file are never overridden by a stray file on disk.
    """
    load_env_file()
    database_url = _env("WORKFLOW_DATABASE_URL", DEFAULT_DATABASE_URL)
    return WorkflowConfig(
        database_url=database_url,
        model=_env("WORKFLOW_MODEL", DEFAULT_MODEL),
        critique_model=_env("WORKFLOW_CRITIQUE_MODEL", "") or _env("WORKFLOW_MODEL", DEFAULT_MODEL),
        # 1 (BGE-M3) like every other package; it was 99, the demo placeholder.
        embedding_model_id=int(_env("WORKFLOW_EMBEDDING_MODEL_ID", str(DEFAULT_EMBEDDING_MODEL_ID))),
        retrieval_k=int(_env("WORKFLOW_RETRIEVAL_K", "15")),
        first_pass_k=max(0, int(_env("WORKFLOW_FIRST_PASS_K", "0"))),
        critic_on_refused=_flag("WORKFLOW_CRITIC_ON_REFUSED"),
        critique_focus=_flag("WORKFLOW_CRITIQUE_FOCUS"),
        lenient_output=_flag("WORKFLOW_LENIENT_OUTPUT", default=True),
        phoenix_endpoint=_env("PHOENIX_COLLECTOR_ENDPOINT", "http://localhost:6006"),
        phoenix_project=_env("PHOENIX_PROJECT_NAME", "nomoscope-agentic-workflow"),
        phoenix_database_url=_env("PHOENIX_DATABASE_URL", database_url.rsplit("/", 1)[0] + "/phoenix"),
        electricity_mix_zone=_env("ECOLOGITS_ELECTRICITY_MIX_ZONE", "EEE"),
        tracing_enabled=_env("WORKFLOW_TRACING", "true").lower() != "false",
        scout=_env("WORKFLOW_SCOUT", "off").lower(),
        tavily_api_key=_env("TAVILY_API_KEY", ""),
        searxng_url=_env("SEARXNG_URL", ""),
        scout_max_ingest=int(_env("WORKFLOW_SCOUT_MAX_INGEST", "2")),
        scout_max_rounds=max(1, int(_env("WORKFLOW_SCOUT_MAX_ROUNDS", "2"))),
    )
