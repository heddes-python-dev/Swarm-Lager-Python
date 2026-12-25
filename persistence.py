"""SQLite Store facade — schema + mixins (≤150 lines)."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from persistence_schema import PRAGMAS, SCHEMA, default_db_path
from store_learning import LearningStoreMixin
from store_runs import RunStoreMixin
from store_users import UserStoreMixin


class Store(UserStoreMixin, LearningStoreMixin, RunStoreMixin):
    def __init__(self, path: str | Path | None = None):
        self.path = Path(path) if path else default_db_path()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()
        self._seed_users()

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.path), timeout=5.0)
        conn.row_factory = sqlite3.Row
        for key, value in PRAGMAS:
            conn.execute(f"PRAGMA {key} = {value}")
        return conn

    def _init_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(SCHEMA)
