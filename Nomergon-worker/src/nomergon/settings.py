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
import threading
from collections.abc import Mapping
from pathlib import Path

from dotenv import dotenv_values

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
