"""The serve loop: one worker, WORKER_CONCURRENCY job slots, plus the encode lane."""

from __future__ import annotations

import logging
import os
import signal
import socket
import sys
import threading
import time
from typing import Any

import psycopg

from . import __version__, db, jobs, runner
from .config import EMBEDDING_MODEL_NAME, WorkerConfig, models_from
from .encoder import EncodeLane, describe_device
from .settings import apply_overrides, keyed_endpoints, overridable_from

log = logging.getLogger("nomergon.worker")

PRUNE_INTERVAL_SECONDS = 24 * 3600.0
#: Long enough for a slot to terminate its job and record the status.
TERM_JOIN_SECONDS = runner.TERM_GRACE_SECONDS + 5.0
#: Back-off ceiling while the database is not reachable at startup.
DB_WAIT_MAX_SECONDS = 30.0


def _connect_when_ready(cfg: WorkerConfig, stop: threading.Event) -> psycopg.Connection[Any] | None:
    """Connect, waiting for the database instead of crashing.

    After a reboot Docker restarts the worker (``restart: unless-stopped``)
    possibly before ``db`` is up, when its name does not even resolve yet:
    one line per new error, a back-off up to 30 s, never a traceback loop.
    Returns None when asked to stop while waiting.
    """
    delay, last = 1.0, None
    while not stop.is_set():
        try:
            conn = db.connect(cfg.database_url)
        except psycopg.OperationalError as exc:
            msg = str(exc).splitlines()[0] if str(exc) else type(exc).__name__
            if msg != last:
                log.warning("database not reachable yet (%s); waiting", msg)
                last = msg
            stop.wait(delay)
            delay = min(delay * 2, DB_WAIT_MAX_SECONDS)
            continue
        if last is not None:
            log.info("database reachable")
        return conn
    return None


class Heartbeat(threading.Thread):
    """Touches ``ops.workers.heartbeat_at`` on its own connection."""

    def __init__(self, cfg: WorkerConfig, stop: threading.Event) -> None:
        super().__init__(name="nomergon-heartbeat", daemon=True)
        self.cfg = cfg
        self.stop_event = stop
        self.running: set[int] = set()
        self._lock = threading.Lock()

    def started(self, job_id: int) -> None:
        with self._lock:
            self.running.add(job_id)

    def finished(self, job_id: int) -> None:
        with self._lock:
            self.running.discard(job_id)

    @property
    def current_job_id(self) -> int | None:
        """``ops.workers.current_job_id`` holds one id: the oldest running job."""
        with self._lock:
            return min(self.running) if self.running else None

    def run(self) -> None:
        conn: psycopg.Connection[Any] | None = None
        try:
            while not self.stop_event.wait(self.cfg.heartbeat_seconds):
                try:
                    if conn is None or conn.closed:
                        conn = db.connect(self.cfg.database_url)
                    db.heartbeat(conn, self.cfg.worker_id, self.current_job_id)
                except Exception as exc:
                    log.warning("heartbeat failed: %s", str(exc).splitlines()[0] if str(exc) else type(exc).__name__)
                    if conn is not None:
                        try:
                            conn.close()
                        except Exception:
                            pass
                        conn = None  # reconnect on the next beat
        finally:
            if conn is not None:
                conn.close()


def configure_logging(level: int = logging.INFO) -> None:
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        stream=sys.stderr,
    )
    # The hub client logs every HEAD it makes while resolving BGE-M3.
    for noisy in ("httpx", "httpcore", "urllib3"):
        logging.getLogger(noisy).setLevel(max(level, logging.WARNING))


FINISH_RETRY_SECONDS = 5.0
FINISH_RETRY_ATTEMPTS = 60  # five minutes of outage before giving up on the row


def _finish_with_retry(
    conn: psycopg.Connection[Any],
    cfg: WorkerConfig,
    job_id: int,
    outcome: runner.JobOutcome,
    stop: threading.Event,
) -> psycopg.Connection[Any]:
    """Write the job's final status, reconnecting as needed; returns the
    connection to keep using (a new one if the old broke)."""
    for attempt in range(1, FINISH_RETRY_ATTEMPTS + 1):
        try:
            if conn.closed:
                conn = db.connect(cfg.database_url)
            if not db.finish_job(conn, job_id, outcome.status, outcome.result, outcome.error):
                log.warning(
                    "job %s was no longer running; its final status (%s) was not recorded", job_id, outcome.status
                )
            return conn
        except Exception as exc:
            log.warning(
                "job %s: could not record final status %s (attempt %d/%d): %s",
                job_id,
                outcome.status,
                attempt,
                FINISH_RETRY_ATTEMPTS,
                str(exc).splitlines()[0],
            )
            try:
                conn.close()
            except Exception:
                pass
            try:
                conn = db.connect(cfg.database_url)
            except Exception:
                pass
            if stop.wait(FINISH_RETRY_SECONDS):
                break
    log.error(
        "job %s: final status %s never recorded; the stale-heartbeat rule will mark it failed", job_id, outcome.status
    )
    return conn


class JobSlot(threading.Thread):
    """One job slot: claims and runs subprocess jobs one at a time, on its own
    connection. ``WORKER_CONCURRENCY`` slots run side by side."""

    def __init__(self, cfg: WorkerConfig, stop: threading.Event, heartbeat: Heartbeat, index: int) -> None:
        super().__init__(name=f"nomergon-slot-{index}", daemon=True)
        self.cfg = cfg
        self.stop_event = stop
        self.heartbeat = heartbeat

    def run(self) -> None:
        conn: psycopg.Connection[Any] | None = None
        try:
            while not self.stop_event.is_set():
                try:
                    if conn is None or conn.closed:
                        conn = db.connect(self.cfg.database_url)
                    job = db.claim_job(
                        conn,
                        self.cfg.worker_id,
                        exclude_types=jobs.IN_PROCESS_JOB_TYPES,
                        singleton_types=jobs.SINGLETON_JOB_TYPES,
                    )
                except Exception:
                    log.exception("%s: claim failed; retrying", self.name)
                    if conn is not None:
                        try:
                            conn.close()
                        except Exception:
                            pass
                    self.stop_event.wait(self.cfg.poll_seconds)
                    continue
                if job is None:
                    self.stop_event.wait(self.cfg.poll_seconds)
                    continue
                job_id = int(job["id"])
                self.heartbeat.started(job_id)
                log.info("job %s (%s) started on %s", job_id, job["job_type"], self.name)
                try:
                    outcome = runner.run_job(conn, self.cfg, job, stop=self.stop_event)
                    # The final status is the one write that must land: retry it
                    # on a fresh connection through a database outage rather than
                    # leave the job "running" with a live heartbeat.
                    conn = _finish_with_retry(conn, self.cfg, job_id, outcome, self.stop_event)
                    log.info(
                        "job %s %s%s",
                        job_id,
                        outcome.status,
                        f": {outcome.error.splitlines()[-1]}" if outcome.error else "",
                    )
                finally:
                    self.heartbeat.finished(job_id)
        finally:
            if conn is not None:
                conn.close()


def _model_problems(models: list[str], env: Any) -> dict[str, str | None]:
    """Why each published model cannot be called with these settings (a missing key, an
    endpoint without its address), None when it can. They stay in the list, where the
    analyst sees them, and the settings dialog says why their jobs would fail."""
    from nomos_llm.providers import model_problem

    return {model: model_problem(model, env) for model in models}


def _follow_settings(cfg: WorkerConfig, conn: psycopg.Connection[Any]) -> psycopg.Connection[Any]:
    """Republish when the .env or the apps' LLM settings change; the connection, reopened
    if needed.

    The pickers read ops.worker_models, so a model added to WORKER_MODELS (or a new
    WORKFLOW_MODEL, the default), in the .env or from an app's settings dialog, is offered
    within a poll interval, with no restart. The dialog reads ops.workers.llm_settings.
    """
    file_changed = cfg.settings is not None and cfg.settings.refresh()
    if conn.closed:
        conn = db.connect(cfg.database_url)
    overrides = db.llm_overrides(conn)
    if not file_changed and overrides == cfg.overrides and cfg.published is not None:
        return conn
    base = cfg.settings.apply(os.environ) if cfg.settings is not None else dict(os.environ)
    env, ignored = apply_overrides(base, overrides)
    models = models_from(env)
    problems = _model_problems(models, env)
    document = {
        "file": overridable_from(base),
        "keyed_endpoints": keyed_endpoints(base),
        "ignored": ignored,
    }
    if overrides != cfg.overrides:
        # Names and values: none of them is a key (settings.override_problem).
        log.info(
            "LLM settings from the apps: %s", ", ".join(f"{k}={v}" for k, v in sorted(overrides.items())) or "none"
        )
    published = (models, problems, document)
    if published != cfg.published:
        for model, problem in problems.items():
            if problem:
                log.warning("model %s cannot be called: %s", model, problem)
        for key, why in ignored.items():
            log.warning("app setting %s ignored: %s", key, why)
        db.publish_models(conn, cfg.worker_id, models, [EMBEDDING_MODEL_NAME], problems)
        db.publish_llm_settings(conn, cfg.worker_id, document)
        if models != cfg.models or cfg.published is None:
            log.info("models published: %s", models or "none")
        cfg.published = published
    # Together, once published: a job slot reads both (runner.job_environment).
    cfg.models = models
    cfg.overrides = overrides
    return conn


def serve(cfg: WorkerConfig) -> None:
    """Register, publish, then claim and run jobs until SIGTERM/SIGINT."""
    stop = threading.Event()

    def _request_stop(signum: int, _frame: Any) -> None:
        log.info("received %s, stopping after the current job", signal.Signals(signum).name)
        stop.set()

    signal.signal(signal.SIGTERM, _request_stop)
    signal.signal(signal.SIGINT, _request_stop)

    conn = _connect_when_ready(cfg, stop)
    if conn is None:
        return
    device = describe_device()
    log.info("worker %s starting (device=%s, models=%s)", cfg.worker_id, device, cfg.models or "none")

    db.apply_schema(conn)
    db.prune_dead_workers(conn, cfg.stale_seconds)
    db.register_worker(conn, cfg.worker_id, socket.gethostname(), device, __version__)
    failed = db.fail_stale_running_jobs(conn, cfg.stale_seconds)
    if failed:
        log.warning("marked %d orphaned running job(s) failed: %s", len(failed), failed)
    # The models, their problems and the settings the dialog shows, with the apps'
    # LLM settings laid over the .env: the first publish of `_follow_settings`.
    conn = _follow_settings(cfg, conn)

    heartbeat = Heartbeat(cfg, stop)
    heartbeat.start()
    encoder = EncodeLane(cfg, stop)
    encoder.start()
    slots = [JobSlot(cfg, stop, heartbeat, n) for n in range(1, cfg.concurrency + 1)]
    for slot in slots:
        slot.start()
    log.info("%d job slot(s); one at a time of: %s", len(slots), ", ".join(jobs.SINGLETON_JOB_TYPES))

    next_prune = time.monotonic()
    try:
        while not stop.is_set():
            if time.monotonic() >= next_prune:
                next_prune = time.monotonic() + PRUNE_INTERVAL_SECONDS
                try:
                    if conn.closed:
                        conn = db.connect(cfg.database_url)
                    pruned = db.prune_events(conn, cfg.event_retention_days)
                    if pruned:
                        log.info("pruned %d job event(s) older than %d days", pruned, cfg.event_retention_days)
                except Exception:
                    log.exception("event pruning failed")
            try:
                conn = _follow_settings(cfg, conn)
            except Exception as exc:
                log.warning("settings not followed: %s", str(exc).splitlines()[0] if str(exc) else type(exc).__name__)
            stop.wait(cfg.poll_seconds)
    finally:
        stop.set()
        deadline = time.monotonic() + TERM_JOIN_SECONDS
        for slot in slots:
            slot.join(timeout=max(0.0, deadline - time.monotonic()))
        heartbeat.join(timeout=2.0)
        encoder.join(timeout=2.0)
        try:
            db.unregister_worker(conn, cfg.worker_id)
        finally:
            conn.close()
        log.info("worker %s stopped", cfg.worker_id)
