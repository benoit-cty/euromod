"""The repo-root .env, re-read while the worker runs.

The container gets .env through ``env_file`` once, when it is created, so a new key or a
new model used to need a restart — which also killed the jobs in flight. The worker now
reads the file itself (docker-compose.yml mounts it read-only at the repo root) and
hands every new job the settings as they are now. The jobs already running keep the
settings they started with.

What the file may change is decided once, at startup: a setting whose value in the
process environment then was the file's came from the file and follows it from now on;
one whose value differs was set by someone else on purpose — the compose file points
PHOENIX_COLLECTOR_ENDPOINT at the ``phoenix`` service where .env says localhost, and
WORKER_DATABASE_URL at the server the container can reach — and keeps it. A few
settings shape the worker process itself (its database, its job slots, the one
directory an ingest may read) and only take effect after a restart; a change to one of
them is logged, and the jobs keep the value the worker runs with, so the two never
disagree.
"""

from __future__ import annotations

import logging
import os
import re
import threading
from collections.abc import Mapping
from pathlib import Path

from dotenv import dotenv_values
from nomos_llm.providers import BUILTIN_PROVIDERS

log = logging.getLogger("nomergon.settings")

#: Settings the worker process itself was built from (`config.load_config`).
_RESTART_ONLY_EXACT = frozenset({"WORKFLOW_DATABASE_URL", "EUROMOD_DATABASE_URL", "NOMOS_REPO_ROOT"})
#: WORKER_* settings a job may follow without a restart.
_WORKER_RELOADABLE = frozenset({"WORKER_MODELS"})


def restart_only(key: str) -> bool:
    """Whether a change of `key` needs a worker restart to take effect."""
    if key in _RESTART_ONLY_EXACT:
        return True
    return key.startswith("WORKER_") and key not in _WORKER_RELOADABLE


class SettingsFile:
    """The .env file as it is now, layered over the environment the worker started with."""

    def __init__(self, path: Path, environ: Mapping[str, str] | None = None) -> None:
        self.path = path
        self._lock = threading.Lock()
        started_with = dict(os.environ if environ is None else environ)
        self._stamp = self._stat()
        self._startup = self._read()
        self._values = self._startup
        #: Keys the process environment held with another value than the file's: never
        #: overridden by the file (the container's own settings, the shell's).
        self._pinned = frozenset(key for key, value in started_with.items() if self._startup.get(key) != value)
        followed = [key for key in self._startup if key not in self._pinned and not restart_only(key)]
        log.info(
            "settings file %s: %d setting(s) followed live, %d fixed by the environment",
            path,
            len(followed),
            len([key for key in self._startup if key in self._pinned]),
        )

    def _stat(self) -> tuple[int, int, int] | None:
        try:
            st = self.path.stat()
        except OSError:
            return None
        return (st.st_mtime_ns, st.st_size, st.st_ino)

    def _read(self) -> dict[str, str]:
        if not self.path.is_file():
            return {}
        return {key: value for key, value in dotenv_values(self.path).items() if value is not None}

    def refresh(self) -> bool:
        """Re-read the file if it changed on disk; whether a value changed."""
        with self._lock:
            stamp = self._stat()
            if stamp == self._stamp:
                return False
            self._stamp = stamp
            try:
                values = self._read()
            except (OSError, UnicodeDecodeError) as exc:
                log.warning("settings file %s not re-read (%s); keeping the last values", self.path, exc)
                return False
            if values == self._values:
                return False
            changed = sorted(k for k in set(values) | set(self._values) if values.get(k) != self._values.get(k))
            self._values = values
        # Names only: values may be keys.
        log.info("settings file re-read; changed: %s", ", ".join(changed))
        later = [key for key in changed if restart_only(key) and key not in self._pinned]
        if later:
            log.warning("changed %s: takes effect after a worker restart", ", ".join(later))
        return True

    def apply(self, env: Mapping[str, str]) -> dict[str, str]:
        """`env` with the file's current values in place of the ones it started with."""
        self.refresh()
        values, startup = self._values, self._startup
        out = dict(env)
        for key in startup:
            if key not in values and key not in self._pinned and not restart_only(key):
                out.pop(key, None)  # removed from the file since startup
        for key, value in values.items():
            if key not in self._pinned and not restart_only(key):
                out[key] = value
        return out


# ------------------------------------------------------- app overrides ----
#
# The LLM settings an analyst changes from the apps' settings dialog, stored in
# ops.llm_settings (db/ops_schema.sql) and laid over the .env for every new job.
# Only models and the address/routing of an OpenAI-compatible endpoint: never a
# key, never a built-in provider's address, never the worker's own settings.

#: The model roles (.env.example "models" section); WORKER_MODELS is the pickers' list.
MODEL_ROLES = (
    "WORKFLOW_MODEL",
    "WORKFLOW_CRITIQUE_MODEL",
    "EVAL_CRITIQUE_MODEL",
    "EVAL_BUILDER_MODEL",
    "EUROMOD_TRANSLATE_MODEL",
)
_MODEL = re.compile(r"^[a-z][a-z0-9_]*/[^\s,]+$")
_ENDPOINT_SETTING = re.compile(r"^([A-Z][A-Z0-9_]*)_LLM_(BASE_URL|RESPONSES_MODELS|MAX_RETRIES)$")
_BASE_URL = re.compile(r"^https?://[^\s@/]+(/[^\s@]*)?$")
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")


def override_problem(key: str, value: str | None) -> str | None:
    """None when `value` may override `key` (None = remove), else why not.

    The same rule as ops.llm_setting_problem, which refuses the write; the worker checks
    again because the table is writable by whoever owns it.
    """
    if value is not None and _CONTROL.search(value):
        return f"{key}: no line breaks or control characters"
    if value is not None and len(value) > 2000:
        return f"{key}: at most 2000 characters"
    if key in MODEL_ROLES:
        if value is None or _MODEL.match(value):
            return None
        return f'{key} is one model, "<provider>/<model>", not {value}'
    if key == "WORKER_MODELS":
        for item in (value or "").split(","):
            if item.strip() and not _MODEL.match(item.strip()):
                return f'WORKER_MODELS: {item.strip()} is not "<provider>/<model>"'
        return None
    match = _ENDPOINT_SETTING.match(key)
    if match is None:
        return f"{key} cannot be set from the app: API keys and the worker's own settings stay in its .env"
    if match.group(1).lower() in BUILTIN_PROVIDERS:
        return f"{match.group(1).lower()}/ is a built-in provider, not an endpoint"
    if value is None:
        return None
    if match.group(2) == "BASE_URL" and not _BASE_URL.match(value):
        return f"{key} is an http(s) address with no user or password in it"
    if match.group(2) == "MAX_RETRIES" and not re.fullmatch(r"[0-9]{1,3}", value):
        return f"{key} is a whole number (0-999)"
    return None


def apply_overrides(env: Mapping[str, str], overrides: Mapping[str, str]) -> tuple[dict[str, str], dict[str, str]]:
    """`env` with the app's LLM settings laid over it; and the ones ignored, with why.

    An app setting wins over the .env and the process environment. One exception keeps
    a key where its owner put it: the address of an endpoint whose key the .env holds
    (`<NAME>_LLM_API_KEY`) is the .env's — an address set from the app would send that
    key to whoever answers there.
    """
    out = dict(env)
    ignored: dict[str, str] = {}
    for key, value in overrides.items():
        problem = override_problem(key, value)
        if problem is None and key.endswith("_LLM_BASE_URL") and env.get(key.removesuffix("BASE_URL") + "API_KEY"):
            problem = "this endpoint's key is in the worker's .env, so its address is too"
        if problem:
            ignored[key] = problem
            continue
        out[key] = value
    return out, ignored


def overridable_from(env: Mapping[str, str]) -> dict[str, str]:
    """The settings of `env` the app may override, as the dialog shows them (an address
    with its password hidden): what the worker's .env says, before the app's settings."""
    out: dict[str, str] = {}
    for key in sorted(env):
        if override_problem(key, None) is None and env[key].strip():
            value = env[key]
            if key.endswith("_LLM_BASE_URL"):
                value = _redact_address(value)
            out[key] = value
    return out


def keyed_endpoints(env: Mapping[str, str]) -> list[str]:
    """The endpoints (`jrc`, …) whose key the environment holds: names only."""
    return sorted(
        key.removesuffix("_LLM_API_KEY").lower()
        for key, value in env.items()
        if key.endswith("_LLM_API_KEY") and value.strip()
    )


def _redact_address(url: str) -> str:
    scheme, sep, rest = url.partition("://")
    authority, slash, path = rest.partition("/")
    if not sep or "@" not in authority:
        return url
    credentials, host = authority.rsplit("@", 1)
    return f"{scheme}://{credentials.split(':', 1)[0]}:***@{host}{slash}{path}"
