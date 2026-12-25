"""WMS SQLite store facade (≤150 lines)."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from wms_repo_master import MasterDataMixin
from wms_repo_stock import StockRepoMixin
from wms_schema import WMS_SCHEMA


class WmsStore(MasterDataMixin, StockRepoMixin):
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init()

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.path), timeout=5.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        return conn

    def _init(self) -> None:
        with self.connect() as conn:
            conn.executescript(WMS_SCHEMA)
