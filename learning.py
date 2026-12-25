"""Learn from errors: state facade over types + engine (≤150 lines)."""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from learning_engine import (
    rebuild_hints,
    suggested_autonomy_delta as engine_delta,
    update_phase,
)
from learning_types import (
    PHASE_DESCRIPTIONS,
    PHASE_LABELS,
    PHASE_ORDER,
    ErrorEvent,
    LearningPhase,
    PhaseTransition,
)

# Re-export for existing imports
__all__ = [
    "ErrorEvent",
    "LearningPhase",
    "LearningState",
    "PHASE_DESCRIPTIONS",
    "PHASE_LABELS",
    "PHASE_ORDER",
    "PhaseTransition",
]


@dataclass
class LearningState:
    events: list[ErrorEvent] = field(default_factory=list)
    task_error_counts: Counter[str] = field(default_factory=Counter)
    source_counts: Counter[str] = field(default_factory=Counter)
    hints: list[str] = field(default_factory=list)
    phase: LearningPhase = LearningPhase.OBSERVE
    phase_progress: float = 0.0
    transitions: list[PhaseTransition] = field(default_factory=list)
    success_streak: int = 0

    def record(self, event: ErrorEvent) -> LearningPhase | None:
        prev = self.phase
        self.events.append(event)
        self.source_counts[event.source] += 1
        if event.task_kind:
            self.task_error_counts[event.task_kind] += 1
        if event.severity >= 4:
            self.success_streak = 0
        self.hints = rebuild_hints(self)
        update_phase(self, event.time_s)
        return self.phase if self.phase != prev else None

    def note_success(self, time_s: float = 0.0) -> LearningPhase | None:
        prev = self.phase
        self.success_streak += 1
        update_phase(self, time_s)
        return self.phase if self.phase != prev else None

    def phase_label(self) -> str:
        return PHASE_LABELS[self.phase]

    def phase_description(self) -> str:
        return PHASE_DESCRIPTIONS[self.phase]

    def phase_index(self) -> int:
        return PHASE_ORDER.index(self.phase)

    def suggested_autonomy_delta(self) -> int:
        return engine_delta(self)

    def summary_rows(self) -> list[tuple[str, str]]:
        return [
            ("Phase", self.phase_label()),
            ("Fortschritt", f"{self.phase_progress:.0f}%"),
            ("Ereignisse", str(len(self.events))),
            ("Hinweise", str(len(self.hints))),
            ("Erfolgs-Serie", str(self.success_streak)),
        ]

    def to_dict(self) -> dict[str, Any]:
        return {
            "phase": self.phase.value,
            "phase_progress": self.phase_progress,
            "success_streak": self.success_streak,
            "events": [asdict(e) for e in self.events],
            "hints": list(self.hints),
            "transitions": [asdict(t) for t in self.transitions],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> LearningState:
        state = cls()
        for e in data.get("events", []):
            state.record(ErrorEvent(**e))
        if "phase" in data:
            try:
                state.phase = LearningPhase(data["phase"])
            except ValueError:
                pass
        state.phase_progress = float(data.get("phase_progress", state.phase_progress))
        state.success_streak = int(data.get("success_streak", 0))
        return state

    def save_json(self, path: str | Path) -> None:
        Path(path).write_text(json.dumps(self.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")

    @classmethod
    def load_json(cls, path: str | Path) -> LearningState:
        p = Path(path)
        if not p.exists():
            return cls()
        return cls.from_dict(json.loads(p.read_text(encoding="utf-8")))
