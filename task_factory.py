import random

from data import ITEMS
from models import GameState, Task
from systems import SYSTEMS


def create_task(kind: str, sku: str, qty: int, rng=None, created_at_s: float = 0) -> Task:
    rng = rng or random.Random()
    item = ITEMS[sku]
    return Task(
        task_id=f"T{rng.getrandbits(64):016x}",
        kind=kind,
        sku=sku,
        qty=qty,
        priority=3 if item.demand >= 2 else 1 + int(item.demand),
        reference=f"AUF-{rng.randint(1000, 9999)}",
        created_at_s=created_at_s,
    )


def add_task(state: GameState, kind: str | None = None, rng=None) -> Task | None:
    if not state.running:
        return None
    rng = rng or random.Random()
    sku = rng.choice(list(ITEMS))
    if kind is None:
        kind = rng.choices(
            ["PICK", "QC", "PACK", "COUNT", "DISPATCH"],
            weights=[3, 1, 1, 1, 1],
        )[0]
    if kind in {"QC", "COUNT"}:
        qty = 1
    elif kind in {"PICK", "PACK", "DISPATCH"}:
        qty = rng.randint(1, 4)
    else:
        max_qty = SYSTEMS[state.system_key].bin_limit_g // ITEMS[sku].weight_g
        qty = rng.randint(1, min(7, max_qty))
    task = create_task(kind, sku, qty, rng, state.sim_time_s)
    state.queue.append(task)
    max_queue = 12
    if len(state.queue) > max_queue:
        dropped = state.queue.pop(0)
        state.missed += 1
        state.error_log.append({
            "time_s": round(state.sim_time_s, 1),
            "kind": "QUEUE_FULL",
            "task": dropped.kind,
            "sku": dropped.sku,
            "detail": (
                f"Auftrag {dropped.kind} ({dropped.sku}) verworfen – "
                f"Warteschlange voll (max. {max_queue}). "
                f"Aufträge öffnen oder Autonomie erhöhen."
            ),
        })
        state.last_event = state.error_log[-1]["detail"]
    return task
