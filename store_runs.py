"""Shift runs and audit-log mixin for Store."""

from __future__ import annotations

import json
from typing import Any

from persistence_schema import now_iso


class RunStoreMixin:
    def save_shift_run(self, record: dict[str, Any], user_id: str | None = None) -> int:
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO shift_runs
                    (started_at, system, autonomy, seed, score, completed, missed,
                     ai, minutes, user_id, payload)
                VALUES (?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    now_iso(),
                    record.get("system"),
                    record.get("autonomy"),
                    record.get("seed"),
                    record.get("score"),
                    record.get("completed"),
                    record.get("missed"),
                    record.get("ai"),
                    record.get("minutes"),
                    user_id,
                    json.dumps(record, ensure_ascii=False),
                ),
            )
            return int(cur.lastrowid)

    def load_shift_runs(self, limit: int = 20) -> list[dict]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT payload, user_id, started_at FROM shift_runs
                ORDER BY id DESC LIMIT ?
                """,
                (limit,),
            ).fetchall()
        out = []
        for r in reversed(rows):
            data = json.loads(r["payload"]) if r["payload"] else {}
            data["_user_id"] = r["user_id"]
            data["_started_at"] = r["started_at"]
            out.append(data)
        return out

    def audit(self, action: str, user_id: str | None = None, detail: str = "") -> None:
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO audit_log (created_at, user_id, action, detail) VALUES (?,?,?,?)",
                (now_iso(), user_id, action, detail),
            )

    def recent_audit(self, limit: int = 50) -> list[dict]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT created_at, user_id, action, detail
                FROM audit_log ORDER BY id DESC LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def optimize(self) -> dict[str, str]:
        with self.connect() as conn:
            conn.execute("ANALYZE")
            conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
            sync = conn.execute("PRAGMA synchronous").fetchone()[0]
        return {"journal_mode": str(mode), "synchronous": str(sync)}
