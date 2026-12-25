"""Learning-event persistence mixin for Store."""

from __future__ import annotations

from typing import Iterable

from learning import ErrorEvent, LearningState
from persistence_schema import now_iso


class LearningStoreMixin:
    def save_learning_event(self, event: ErrorEvent) -> None:
        self.save_learning_events([event])

    def save_learning_events(self, events: Iterable[ErrorEvent]) -> int:
        rows = [
            (
                e.time_s, e.kind, e.source, e.task_kind,
                e.bot_id, e.detail, e.severity, now_iso(),
            )
            for e in events
        ]
        if not rows:
            return 0
        with self.connect() as conn:
            conn.executemany(
                """
                INSERT INTO learning_events
                    (time_s, kind, source, task_kind, bot_id, detail, severity, created_at)
                VALUES (?,?,?,?,?,?,?,?)
                """,
                rows,
            )
        return len(rows)

    def load_learning_events(self, limit: int = 500) -> list[ErrorEvent]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT time_s, kind, source, task_kind, bot_id, detail, severity
                FROM learning_events ORDER BY id DESC LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [
            ErrorEvent(
                time_s=r["time_s"], kind=r["kind"], source=r["source"],
                task_kind=r["task_kind"], bot_id=r["bot_id"],
                detail=r["detail"] or "", severity=r["severity"],
            )
            for r in reversed(rows)
        ]

    def load_learning_state(self) -> LearningState:
        state = LearningState()
        for event in self.load_learning_events():
            state.record(event)
        return state
