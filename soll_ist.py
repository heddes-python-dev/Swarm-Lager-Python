"""Structured Soll/Ist comparison for people, robotics and AI.

Produces rows: (domain, soll, ist, delta_signal) for the status window
and admin dashboards.
"""

from __future__ import annotations

from policy import (
    AI_FEATURE_LABELS, HUMAN_ROLE_LABELS, ROBOT_ROLE_LABELS,
    autonomy_mode, capable_actor,
)
from systems import SYSTEMS


def compare(state, core=None, recommendations: int = 0, learning=None) -> list[tuple]:
    """Return list of (domain, soll, ist, signal)."""
    profile = SYSTEMS[state.system_key]
    rows = []
    rows.append(_human_row(state, profile))
    rows.append(_robot_row(state, core))
    rows.append(_ai_row(state, core, recommendations))
    rows.append(_throughput_row(state, core))
    if learning is not None:
        rows.append(_learning_row(learning))
    return rows


def _human_row(state, profile) -> tuple:
    roles = [HUMAN_ROLE_LABELS[k] for k, on in state.policy.human_roles.items() if on]
    soll = f"1 MA · Rollen: {', '.join(roles) or 'keine'}"
    pending = sum(
        (t.assigned_actor or capable_actor(state, t, profile)) == "human"
        for t in state.queue
    )
    status = f"Arbeitet · {state.human_busy}s" if state.human_busy else "Bereit"
    ist = (
        f"{status} · {state.human_tasks} Handlungen · "
        f"Belastung {state.fatigue}% · Qualität {state.quality}%"
    )
    if pending and state.human_busy:
        signal = f"Rückstand: {pending} offene MA-Aufgaben"
    elif state.quality < 90:
        signal = f"Qualität unter Soll ({state.quality}% < 90%)"
    elif state.fatigue > 70:
        signal = f"Hohe Belastung ({state.fatigue}%)"
    else:
        signal = "Im Soll" if not pending else f"{pending} Aufgaben wartend"
    return ("Mensch", soll, ist, signal)


def _robot_row(state, core) -> tuple:
    bots = state.bots
    roles = [ROBOT_ROLE_LABELS[k] for k, on in state.policy.robot_roles.items() if on]
    soll = f"{len(bots)} Bots · Fähigkeiten: {', '.join(roles) or 'keine'}"
    reserve = core.model["battery"]["reserve_pct"] if core else 20
    ready = sum(
        b.busy <= 0 and not b.charging and b.battery > reserve and b.failure_remaining <= 0
        for b in bots
    )
    moving = sum(b.busy > 0 and b.failure_remaining <= 0 for b in bots)
    charging = sum(bool(b.charging) for b in bots)
    failed = sum(b.failure_remaining > 0 for b in bots)
    avg_bat = sum(b.battery for b in bots) / len(bots) if bots else 0
    ist = f"{ready} bereit · {moving} belegt · {charging} laden · {failed} Ausfall · Ø Akku {avg_bat:.0f}%"
    if failed:
        signal = f"{failed} Bot(s) außer Soll (Reparatur)"
    elif ready == 0 and state.queue:
        signal = "Kein Bot bereit bei offener Warteschlange"
    elif avg_bat < reserve + 10:
        signal = "Akkustand nahe Reserve – Ladeplanung prüfen"
    else:
        signal = "Im Soll"
    return ("Robotik", soll, ist, signal)


def _ai_row(state, core, recommendations: int) -> tuple:
    features = [AI_FEATURE_LABELS[k] for k, on in state.policy.ai_features.items() if on]
    soll = f"{autonomy_mode(state)} · {state.policy.autonomy}% · {', '.join(features) or 'keine'}"
    active = sum(t.assigned_by_ai for t in state.queue)
    if core:
        active += sum(entry[5] for entry in core.work.pending)
    ist = (
        f"{state.ai_assignments} Zuweisungen erledigt · {active} offen · "
        f"{recommendations} Empfehlungen"
    )
    assignment_on = state.policy.ai_features.get("ASSIGNMENT", False)
    if not assignment_on or state.policy.autonomy < 25:
        signal = "Auto-Zuweisung nicht aktiv (unter Soll-Autonomie)"
    elif state.policy.autonomy >= 75 and state.queue and active == 0 and state.ai_assignments == 0:
        signal = "Abweichung: hohe Autonomie, aber keine KI-Zuweisung"
    elif state.policy.autonomy >= 75:
        signal = "Automatik aktiv"
    else:
        signal = "Assistenzmodus"
    return ("KI", soll, ist, signal)


def _throughput_row(state, core) -> tuple:
    elapsed = max(1, getattr(core, "elapsed_s", 0) or (state.policy.shift_minutes * 60 - state.seconds))
    rate = round(state.completed / (elapsed / 60), 2) if elapsed else 0
    soll = f"Schicht {state.policy.shift_minutes} min · Intervall {state.policy.order_interval}s"
    ist = f"{state.completed} fertig · {state.missed} verpasst · {rate}/min"
    if state.missed > 0:
        signal = f"{state.missed} verpasste Aufträge (unter Soll)"
    elif rate == 0 and elapsed > 30:
        signal = "Noch kein Durchsatz"
    else:
        signal = "Im Plan" if state.missed == 0 else "Abweichung"
    return ("Durchsatz", soll, ist, signal)


def _learning_row(learning) -> tuple:
    n = len(learning.events)
    soll = "Fehler → Hinweise → ggf. Autonomie anpassen"
    delta = learning.suggested_autonomy_delta()
    ist = f"{n} Fehlerereignisse · Hinweis Δ Autonomie {delta:+d}"
    top = learning.hints[0] if learning.hints else "—"
    signal = top[:80]
    return ("Lernen", soll, ist, signal)
