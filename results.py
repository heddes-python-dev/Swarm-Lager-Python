from collections import Counter

from models import GameState
from systems import SYSTEMS

ERROR_LABELS = {
    "QUEUE_FULL": "Warteschlange voll (Auftrag verworfen)",
    "PICK_FAIL": "Kommissionierung fehlgeschlagen",
    "PICK_PARTIAL": "Kommissionierung unvollständig",
    "PUTAWAY_FULL": "Einlagerung: kein Platz",
    "PUTAWAY_REJECT": "Einlagerung abgelehnt",
    "COUNT_MISSING": "Inventur: kein Bestand",
    "COUNT_MISMATCH": "Inventurabweichung",
}


def shift_report(state: GameState, history: list[dict]) -> tuple[dict, str]:
    policy = state.policy
    record = {
        "system": SYSTEMS[state.system_key].name,
        "autonomy": policy.autonomy,
        "seed": policy.seed,
        "score": state.score,
        "completed": state.completed,
        "missed": state.missed,
        "ai": state.ai_assignments,
        "minutes": policy.shift_minutes,
        "score_rate": state.score / policy.shift_minutes,
        "completed_rate": state.completed / policy.shift_minutes,
        "missed_rate": state.missed / policy.shift_minutes,
    }
    message = (
        f"System: {record['system']} · Schicht: {policy.shift_minutes} Min.\n"
        f"Ergebnis: {record['score']} Punkte · {record['completed']} Aufträge · "
        f"{record['missed']} Fehler\n"
        f"KI-Zuweisungen: {record['ai']} · Autonomie: {policy.autonomy}% · Seed: {policy.seed}\n"
        f"Aufgaben Mensch/Robotik: {state.human_tasks}/{state.robot_tasks}"
    )
    if state.error_log:
        counts = Counter(e.get("kind", "?") for e in state.error_log)
        message += "\n\nFehlerarten:"
        for kind, n in counts.most_common():
            message += f"\n  · {ERROR_LABELS.get(kind, kind)}: {n}×"
        message += "\nLetzte Einträge:"
        for e in state.error_log[-5:]:
            message += f"\n  · t={e.get('time_s', '?')}s  {e.get('detail', e.get('kind'))}"
    if history:
        previous = history[-1]
        message += (
            f"\n\nVergleich zum vorherigen Lauf ({previous['system']}, "
            f"KI {previous['autonomy']}%, Seed {previous['seed']}, {previous['minutes']} Min.):\n"
            f"Punkte {record['score'] - previous['score']:+} · "
            f"Aufträge {record['completed'] - previous['completed']:+} · "
            f"Fehler {record['missed'] - previous['missed']:+}\n"
            f"Pro Minute: Punkte {record['score_rate'] - previous['score_rate']:+.1f} · "
            f"Aufträge {record['completed_rate'] - previous['completed_rate']:+.1f} · "
            f"Fehler {record['missed_rate'] - previous['missed_rate']:+.1f}"
        )
    return record, message
