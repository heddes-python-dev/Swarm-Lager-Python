"""Learning domain types, phases and labels."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class LearningPhase(str, Enum):
    OBSERVE = "OBSERVE"
    DETECT = "DETECT"
    SUGGEST = "SUGGEST"
    ADAPT = "ADAPT"
    STABILIZE = "STABILIZE"


PHASE_ORDER = [
    LearningPhase.OBSERVE,
    LearningPhase.DETECT,
    LearningPhase.SUGGEST,
    LearningPhase.ADAPT,
    LearningPhase.STABILIZE,
]

PHASE_LABELS = {
    LearningPhase.OBSERVE: "1 · Beobachten",
    LearningPhase.DETECT: "2 · Muster erkennen",
    LearningPhase.SUGGEST: "3 · Vorschlagen",
    LearningPhase.ADAPT: "4 · Anpassen",
    LearningPhase.STABILIZE: "5 · Stabilisieren",
}

PHASE_DESCRIPTIONS = {
    LearningPhase.OBSERVE: "Baseline: Fehler zählen, noch keine Steuerung.",
    LearningPhase.DETECT: "Hotspots und Quellen-Muster werden erkannt.",
    LearningPhase.SUGGEST: "Hinweise und Autonomie-Δ für den Admin.",
    LearningPhase.ADAPT: "Prioritätsstrafen und stärkere Empfehlungen aktiv.",
    LearningPhase.STABILIZE: "Wenig neue Fehler – Niveau halten oder zurück.",
}


@dataclass
class ErrorEvent:
    time_s: float
    kind: str
    source: str
    task_kind: str | None = None
    bot_id: str | None = None
    detail: str = ""
    severity: int = 1


@dataclass
class PhaseTransition:
    time_s: float
    from_phase: str
    to_phase: str
    reason: str
