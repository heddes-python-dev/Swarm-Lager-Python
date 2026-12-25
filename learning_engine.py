"""Phase transitions, hints and autonomy suggestions (pure logic)."""

from __future__ import annotations

from learning_types import (
    PHASE_LABELS,
    LearningPhase,
    PhaseTransition,
)


def pattern_score(state) -> int:
    score = 0
    if any(c >= 2 for c in state.task_error_counts.values()):
        score += 1
    if state.source_counts.get("robot", 0) >= 2:
        score += 1
    if state.source_counts.get("human", 0) >= 2:
        score += 1
    stalls = sum(
        1 for e in state.events
        if e.kind in {"STALL", "TRAFFIC_JAM", "LIFT_JAM", "BOT_FAILURE"}
    )
    if stalls >= 2:
        score += 1
    return score


def transition_reason(state, target: LearningPhase, n: int, severe: int, patterns: int) -> str:
    if target == LearningPhase.DETECT:
        return f"{n} Ereignisse, Muster-Score {patterns}"
    if target == LearningPhase.SUGGEST:
        return f"Hinweise bereit (n={n}, severe={severe})"
    if target == LearningPhase.ADAPT:
        return f"Anpassung aktiv (n={n}, severe={severe})"
    if target == LearningPhase.STABILIZE:
        return f"Erfolgs-Serie {state.success_streak}"
    return "Baseline"


def update_phase(state, time_s: float) -> None:
    n = len(state.events)
    severe = sum(1 for e in state.events if e.severity >= 4)
    patterns = pattern_score(state)
    target = LearningPhase.OBSERVE
    progress = 0.0

    if n == 0:
        target, progress = LearningPhase.OBSERVE, 0.0
    elif n < 3:
        target, progress = LearningPhase.OBSERVE, min(100.0, n / 3 * 100)
    elif patterns < 2:
        target = LearningPhase.DETECT
        progress = min(100.0, 40 + patterns * 30)
    elif severe >= 2 or n >= 8:
        if state.success_streak >= 5 and severe < 2:
            target = LearningPhase.STABILIZE
            progress = min(100.0, state.success_streak * 15)
        elif n >= 12 or severe >= 3:
            target = LearningPhase.ADAPT
            progress = min(100.0, 30 + n * 4 + severe * 10)
        else:
            target = LearningPhase.SUGGEST
            progress = min(100.0, 20 + n * 6)
    else:
        target = LearningPhase.DETECT
        progress = min(100.0, 50 + n * 8)

    if state.phase == LearningPhase.STABILIZE and severe >= 3:
        recent_severe = sum(1 for e in state.events[-5:] if e.severity >= 4)
        if recent_severe >= 2:
            target = LearningPhase.SUGGEST
            progress = 50.0

    if target != state.phase:
        state.transitions.append(PhaseTransition(
            time_s=time_s,
            from_phase=state.phase.value,
            to_phase=target.value,
            reason=transition_reason(state, target, n, severe, patterns),
        ))
        state.phase = target
    state.phase_progress = round(progress, 1)


def rebuild_hints(state) -> list[str]:
    hints: list[str] = []
    total = len(state.events)
    if total == 0:
        return ["Phase Beobachten: noch keine Fehler – Baseline sammeln."]
    hints.append(f"Phase: {PHASE_LABELS[state.phase]} ({state.phase_progress:.0f}%)")
    if state.task_error_counts:
        top_task, n = state.task_error_counts.most_common(1)[0]
        if n >= 2:
            hints.append(f"Aufgabe {top_task}: {n} Fehler – Priorität senken oder QC prüfen.")
    human_n = state.source_counts.get("human", 0)
    robot_n = state.source_counts.get("robot", 0)
    if human_n >= 3 and human_n > robot_n * 2:
        hints.append("Viele menschliche Fehler – Schulung oder einfachere Scans.")
    if robot_n >= 3:
        hints.append("Robotik-Störungen – MTBF prüfen, Fault vs. echt trennen.")
    severe = sum(1 for e in state.events if e.severity >= 4)
    if severe >= 2:
        hints.append(f"{severe} schwere Vorfälle – Autonomie senken empfohlen.")
    stalls = sum(1 for e in state.events if e.kind in {"STALL", "TRAFFIC_JAM", "LIFT_JAM"})
    if stalls >= 2:
        hints.append("Verkehr/Blockaden – TRAFFIC-KI oder Intervall anpassen.")
    if state.phase == LearningPhase.STABILIZE:
        hints.append("Stabil: Erfolge halten, bei neuen Schwerfehlern zurück zu Vorschlagen.")
    if len(hints) == 1:
        hints.append(f"{total} Ereignis(se) – kein Muster über Schwelle.")
    return hints[:7]


def suggested_autonomy_delta(state) -> int:
    if state.phase in {LearningPhase.OBSERVE, LearningPhase.DETECT}:
        return 0
    severe = sum(1 for e in state.events[-10:] if e.severity >= 4)
    if state.phase == LearningPhase.ADAPT:
        if severe >= 3:
            return -20
        if severe >= 1:
            return -10
        return -5
    if state.phase == LearningPhase.SUGGEST:
        if severe >= 2:
            return -10
        if severe >= 1:
            return -5
        return 0
    if state.success_streak >= 5 and severe == 0:
        return 5
    return 0
