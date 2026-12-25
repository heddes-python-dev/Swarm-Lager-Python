from models import GameState, Task
from policy import capable_actor
from robots import available_bot
from systems import SYSTEMS
from task_factory import add_task as _add_task, create_task
from warehouse import available_locations, count_stock, find_bin, location_name, remove_stock, store_stock


def add_task(state: GameState, kind: str | None = None, rng=None) -> Task | None:
    return _add_task(state, kind, rng)


def complete_task(
    state: GameState, task: Task, answers: dict, actor: str = "human",
    ai_assigned: bool = False, rng=None,
) -> tuple[str, int | None]:
    if task.kind == "PICK":
        result = remove_stock(state, task.sku, answers["qty"])
        if not result["ok"]:
            _miss(state, "PICK_FAIL", task, f"Kommissionierung: {task.sku} nicht erreichbar.")
            return f"Kommissionierung fehlgeschlagen: {task.sku} nicht erreichbar.", None
        if result["taken"] == task.qty:
            state.score += task.priority * 100 + result["taken"] * 5
        else:
            _miss(state, "PICK_PARTIAL", task,
                  f"Kommissionierung: nur {result['taken']}/{task.qty}x {task.sku}.")
        _record_actor(state, actor, ai_assigned)
        if actor == "human":
            state.human_busy = 3
            state.fatigue = min(100, state.fatigue + 5)
        return f"Port-Pick abgeschlossen: {result['taken']}x {task.sku} bereitgestellt.", result["slot"]

    if task.kind == "PUTAWAY":
        if answers["location"] == "full":
            _miss(state, "PUTAWAY_FULL", task, "Einlagerung: kein kompatibler Lagerplatz.")
            return "Einlagerung fehlgeschlagen: kein kompatibler Lagerplatz verfügbar.", None
        slot = int(answers["location"])
        if not store_stock(state, task.sku, task.qty, slot):
            _miss(state, "PUTAWAY_REJECT", task,
                  "Einlagerung: Gewicht, Format oder Platz unzulässig.")
            return "Einlagerung fehlgeschlagen: Gewicht, Format oder Lagerplatz unzulässig.", None
        state.score += 80
        _record_actor(state, actor, ai_assigned)
        target = slot if actor == "robot" else None
        if actor == "human":
            state.human_busy = 5
            state.fatigue = min(100, state.fatigue + 8)
        worker = "Bot" if actor == "robot" else "Mitarbeitende"
        return f"{worker} lagern {task.qty}x {task.sku} in {location_name(slot, state.system_key)} ein.", target

    message = _complete_human_task(state, task, answers, actor, rng)
    state.score += {"RECEIVE": 80, "QC": 110, "PACK": 100, "COUNT": 130, "DISPATCH": 150}[task.kind]
    _record_actor(state, actor, ai_assigned)
    target = _robot_target(state, task, answers) if actor == "robot" else None
    if actor == "human":
        state.human_busy = 6 if task.kind == "DISPATCH" else 3
        state.fatigue = min(100, state.fatigue + 8)
    return message, target


def _miss(state: GameState, kind: str, task: Task, detail: str) -> None:
    state.missed += 1
    state.error_log.append({
        "time_s": round(state.sim_time_s, 1),
        "kind": kind,
        "task": task.kind,
        "sku": task.sku,
        "detail": detail,
    })


def _record_actor(state: GameState, actor: str, ai_assigned: bool):
    state.ai_assignments += int(ai_assigned)
    if actor == "robot":
        state.robot_tasks += 1
    else:
        state.human_tasks += 1


def _robot_target(state: GameState, task: Task, answers: dict) -> int:
    if task.kind in {"COUNT", "PUTAWAY"} and answers.get("location", "").isdigit():
        return int(answers["location"])
    source = find_bin(state, task.sku)
    return source["slot"] if source else 0


def _complete_human_task(state: GameState, task: Task, answers: dict, actor: str, rng) -> str:
    if task.kind == "RECEIVE":
        state.queue.append(create_task("PUTAWAY", task.sku, answers["qty"], rng, state.sim_time_s))
        return "Wareneingang gebucht; Einlagerungsauftrag wurde angelegt."
    if task.kind == "COUNT":
        if answers["location"] == "missing":
            _miss(state, "COUNT_MISSING", task, "Inventur: kein Bestand am Lagerplatz.")
            return "Inventur abgebrochen: kein Bestand am Lagerplatz gefunden."
        if not count_stock(state, task.sku, int(answers["location"]), answers["qty"]):
            _miss(state, "COUNT_MISMATCH", task, "Inventur: Bestand nicht zuordenbar.")
            return "Inventurabweichung: Bestand konnte nicht zugeordnet werden."
        return "Inventurzählung und Bestandsabgleich abgeschlossen."
    if task.kind == "QC":
        if answers["result"] == "hold":
            state.quality = max(60, state.quality - 5)
            return "Ware gesperrt und Abweichung gemeldet."
        return "Qualitätsprüfung bestanden."
    if task.kind == "PACK":
        if actor == "robot":
            return f"Greifarm verpackt und etikettiert den standardisierten Auftrag ({answers['package']})."
        if SYSTEMS[state.system_key].robotic_pick:
            return f"Greifarm unterstützt den standardisierten Pick; Mitarbeitende verpacken in {answers['package']}."
        return f"Mitarbeitende verpacken und kennzeichnen den Auftrag ({answers['package']})."
    return "Sendung geprüft und für den Versand freigegeben."


def automated_answers(state: GameState, task: Task) -> dict:
    source = find_bin(state, task.sku)
    answers = {
        "reference": task.reference, "sku": task.sku, "qty": task.qty,
        "tote": True, "port_pick": True, "damage": True,
        "delivery": True, "address": True, "release": True,
        "result": "pass", "package": "medium",
        "location": str(source["slot"]) if source else "missing",
    }
    if task.kind == "PUTAWAY":
        choices = available_locations(state, task.sku, task.qty)
        answers["location"] = choices[0][0] if choices else "full"
    elif task.kind == "COUNT" and source:
        answers["qty"] = state.stacks[source["slot"]][source["level"]].qty
    return answers


def auto_complete_task(state: GameState, task: Task, rng=None) -> tuple[str, int | None] | None:
    actor = task.assigned_actor or capable_actor(state, task, SYSTEMS[state.system_key])
    if actor is None or actor == "human":
        return None
    if actor == "robot" and available_bot(state) is None:
        return None
    event, target = complete_task(
        state, task, automated_answers(state, task), actor, ai_assigned=True, rng=rng,
    )
    state.completed += 1
    return event, target


