"""Optional learning-from-errors port."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from learning_types import ErrorEvent, LearningPhase


@runtime_checkable
class LearningPort(Protocol):
    def record(self, event: ErrorEvent) -> LearningPhase | None:
        """Store error/fault event; may return new phase."""

    def suggested_autonomy_delta(self) -> int: ...

    def phase_label(self) -> str: ...

    def summary_rows(self) -> list[tuple[str, str]]: ...
