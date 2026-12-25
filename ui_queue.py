import tkinter as tk

from data import ITEMS, TASK_LABELS
from models import GameState
from policy import capable_actor
from robots import available_bot
from systems import SYSTEMS

# Cache last queue fingerprint so we do not rebuild buttons every tick
_last_fingerprint = None


def refresh_queue(frame, state: GameState, choose_task):
    global _last_fingerprint
    fingerprint = _queue_fingerprint(state)
    if fingerprint == _last_fingerprint and frame.winfo_children():
        # Only update button states if structure unchanged
        _update_states(frame, state)
        return
    _last_fingerprint = fingerprint
    for child in frame.winfo_children():
        child.destroy()
    for task in state.queue:
        item = ITEMS[task.sku]
        actor = task.assigned_actor or capable_actor(state, task, SYSTEMS[state.system_key])
        human_busy = actor == "human" and state.human_busy > 0
        needs_bot = actor == "robot" or task.kind == "PICK"
        robot_busy = needs_bot and available_bot(state) is None
        assignment = "KI-Zuweisung" if task.assigned_by_ai else {
            "human": "Mensch", "robot": "Robotik", None: "Nicht besetzt",
        }[actor]
        button = tk.Button(
            frame,
            text=f"{TASK_LABELS[task.kind].upper()} · {task.qty}x ({assignment})\n"
            f"{item.name} · Auftrag öffnen",
            justify="left",
            anchor="w",
            wraplength=220,
            command=lambda selected=task: choose_task(selected),
            state=_button_state(state, actor, human_busy, robot_busy),
        )
        button._task_id = task.task_id  # type: ignore[attr-defined]
        button.pack(fill="x", pady=3)


def _queue_fingerprint(state: GameState):
    return (
        state.running,
        tuple(
            (t.task_id, t.kind, t.sku, t.qty, t.assigned_actor, t.assigned_by_ai)
            for t in state.queue
        ),
        state.human_busy > 0,
        tuple(
            (b.bot_id, b.busy > 0, b.charging > 0, b.failure_remaining > 0, b.battery)
            for b in state.bots
        ),
        state.active_workflow,
    )


def _button_state(state, actor, human_busy, robot_busy):
    if not state.running or actor is None or human_busy or robot_busy or state.active_workflow:
        return "disabled"
    return "normal"


def _update_states(frame, state: GameState):
    by_id = {t.task_id: t for t in state.queue}
    for child in frame.winfo_children():
        task_id = getattr(child, "_task_id", None)
        task = by_id.get(task_id)
        if task is None:
            continue
        actor = task.assigned_actor or capable_actor(state, task, SYSTEMS[state.system_key])
        human_busy = actor == "human" and state.human_busy > 0
        needs_bot = actor == "robot" or task.kind == "PICK"
        robot_busy = needs_bot and available_bot(state) is None
        child.configure(state=_button_state(state, actor, human_busy, robot_busy))
