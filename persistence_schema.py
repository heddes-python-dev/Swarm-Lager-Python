"""SQLite schema, pragmas and path helpers for core Store."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id      TEXT PRIMARY KEY,
    display_name TEXT NOT NULL,
    role         TEXT NOT NULL,
    pin          TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS learning_events (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    time_s     REAL NOT NULL,
    kind       TEXT NOT NULL,
    source     TEXT NOT NULL,
    task_kind  TEXT,
    bot_id     TEXT,
    detail     TEXT,
    severity   INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS shift_runs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at  TEXT NOT NULL,
    system      TEXT,
    autonomy    INTEGER,
    seed        INTEGER,
    score       INTEGER,
    completed   INTEGER,
    missed      INTEGER,
    ai          INTEGER,
    minutes     INTEGER,
    user_id     TEXT,
    payload     TEXT
);

CREATE TABLE IF NOT EXISTS audit_log (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    user_id    TEXT,
    action     TEXT NOT NULL,
    detail     TEXT
);

CREATE INDEX IF NOT EXISTS idx_learning_id_desc ON learning_events (id DESC);
CREATE INDEX IF NOT EXISTS idx_learning_source_kind ON learning_events (source, kind);
CREATE INDEX IF NOT EXISTS idx_learning_created ON learning_events (created_at);
CREATE INDEX IF NOT EXISTS idx_shift_started ON shift_runs (started_at DESC);
CREATE INDEX IF NOT EXISTS idx_shift_user ON shift_runs (user_id);
CREATE INDEX IF NOT EXISTS idx_audit_created ON audit_log (created_at DESC);
CREATE INDEX IF NOT EXISTS idx_audit_user_action ON audit_log (user_id, action);
"""

PRAGMAS = (
    ("journal_mode", "WAL"),
    ("synchronous", "NORMAL"),
    ("temp_store", "MEMORY"),
    ("mmap_size", 64 * 1024 * 1024),
    ("cache_size", -8 * 1024),
    ("busy_timeout", 5000),
    ("foreign_keys", "ON"),
)


def default_db_path() -> Path:
    root = Path(__file__).resolve().parent / "data"
    root.mkdir(parents=True, exist_ok=True)
    return root / "swarm_lager.db"


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
