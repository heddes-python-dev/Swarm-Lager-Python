import math

from data import ITEMS
from engine import complete_task
from models import Task
from robots import available_bot
from warehouse import find_bin


class ManualWork:
    def __init__(self, scheduler):
        self.scheduler = scheduler

    def begin(self, task: Task, actor: str):
        core = self.scheduler.core
        task.assigned_actor = actor
        task.assigned_resource = "EMP-1" if actor == "human" else None
        task.started_at_s = core.sim_time_s
        task.service_s = self.scheduler._sample(
            "service_seconds", actor, task.kind, task.task_id,
        )
        if actor == "human":
            core.state.human_busy = max(1, math.ceil(task.service_s))
        if task.kind != "PICK" and actor != "robot":
            core.emit("task_started", task_id=task.task_id, task=task.kind,
                      actor=actor, resource=task.assigned_resource, manual=True,
                      service_s=round(task.service_s, 2))
            return
        bot = available_bot(core.state, core.model["battery"]["reserve_pct"])
        if bot is None:
            raise RuntimeError("No robot is available for the selected task")
        source = find_bin(core.state, task.sku)
        slot = source["slot"] if source else 0
        plans = [core.fleet.plan(
            bot, bot.location_slot, slot, core.sim_time_s,
            source["level"] if source else 0,
        )]
        if task.kind == "PICK":
            plans.append(core.fleet.plan(bot, slot, None, plans[0].arrival_s))
        payload_kg = ITEMS[task.sku].weight_g * task.qty / 1000
        _, repair_s = core.fleet.start_route(
            bot, plans, None if task.kind == "PICK" else slot, payload_kg=payload_kg,
        )
        task.assigned_resource = bot.bot_id if actor == "robot" else "EMP-1"
        core.emit("task_started", task_id=task.task_id, task=task.kind,
                  actor=actor, resource=task.assigned_resource, bot=bot.bot_id,
                  manual=True, travel_s=round(plans[-1].arrival_s - core.sim_time_s, 2),
                  repair_s=repair_s)

    def complete(self, task: Task, answers: dict, actor: str, ai_assigned: bool):
        core = self.scheduler.core
        before = {item.task_id: item for item in core.state.queue}
        event, _ = complete_task(
            core.state, task, answers, actor, ai_assigned, rng=core.identity_rng,
        )
        core.state.completed += 1
        service = task.service_s or self.scheduler._sample(
            "service_seconds", actor, task.kind, task.task_id,
        )
        if actor == "human":
            core.state.human_busy = 0
        self.scheduler._record_cycle(task)
        core.emit("task_completed", task_id=task.task_id, task=task.kind, actor=actor,
                  resource=task.assigned_resource or actor, service_s=round(service, 2),
                  cycle_s=round(core.elapsed_s - task.created_at_s, 2), result=event)
        self._emit_child_tasks(before, task.task_id)
        return event, None

    def _emit_child_tasks(self, previous: dict[str, Task], parent_id: str):
        core = self.scheduler.core
        current_ids = {task.task_id for task in core.state.queue}
        for task_id, task in previous.items():
            if task_id not in current_ids:
                core.emit("task_dropped", task_id=task.task_id, task=task.kind,
                          reason="queue_capacity")
        for task in core.state.queue:
            if task.task_id not in previous:
                core.emit("task_arrived", task_id=task.task_id, task=task.kind,
                          sku=task.sku, qty=task.qty, source="process",
                          parent_task_id=parent_id)
