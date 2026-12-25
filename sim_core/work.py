import hashlib
import heapq
import math
import random

from engine import automated_answers, complete_task
from models import Task
from robots import available_bot
from data import ITEMS
from sim_core.manual_work import ManualWork
from warehouse import find_bin


class WorkScheduler:
    def __init__(self, core):
        self.core = core
        self.pending = []
        self.cycle_times = []
        self.completed_picks = 0
        self.manual = ManualWork(self)

    def start(self, task: Task, actor: str, ai_assigned: bool) -> bool:
        state = self.core.state
        service = self._sample("service_seconds", actor, task.kind, task.task_id)
        due_s = self.core.sim_time_s + service
        bot = None
        if actor == "robot" or task.kind == "PICK":
            bot = available_bot(state, self.core.model["battery"]["reserve_pct"])
            if bot is None:
                return False
            source = find_bin(state, task.sku)
            slot = source["slot"] if source else 0
            outbound = self.core.fleet.plan(
                bot, bot.location_slot, slot, self.core.sim_time_s,
                source["level"] if source else 0,
            )
            plans = [outbound]
            if task.kind == "PICK":
                return_start = outbound.arrival_s + (service if actor == "robot" else 0)
                plans.append(self.core.fleet.plan(bot, slot, None, return_start))
                due_s = plans[-1].arrival_s + (service if actor == "human" else 0)
            else:
                due_s = outbound.arrival_s + service
            travel_s = plans[-1].arrival_s - self.core.sim_time_s
            bot_service = service if actor == "robot" and task.kind != "PICK" else 0
            payload_kg = ITEMS[task.sku].weight_g * task.qty / 1000
            _, repair_s = self.core.fleet.start_route(
                bot, plans, None if task.kind == "PICK" else slot, bot_service, payload_kg,
            )
            due_s += repair_s
        else:
            travel_s = 0
        due = max(self.core.elapsed_s + 1, math.ceil(due_s))
        if actor == "human":
            state.human_busy = max(1, math.ceil(service))
        task.assigned_actor = actor
        task.assigned_resource = bot.bot_id if actor == "robot" and bot else "EMP-1"
        task.assigned_by_ai = ai_assigned
        task.started_at_s = self.core.sim_time_s
        task.service_s = service
        state.queue.remove(task)
        heapq.heappush(
            self.pending, (due, task.task_id, task, automated_answers(state, task), actor, ai_assigned),
        )
        self.core.emit("task_started", task_id=task.task_id, task=task.kind, actor=actor,
                       resource=task.assigned_resource, service_s=round(service, 2),
                       bot=bot.bot_id if bot else None,
                       travel_s=round(travel_s, 2), due_s=due)
        return True

    def begin_manual(self, task: Task, actor: str):
        self.manual.begin(task, actor)

    def complete_due(self):
        while self.pending and self.pending[0][0] <= self.core.elapsed_s:
            _, _, task, answers, actor, ai_assigned = heapq.heappop(self.pending)
            self._finish(task, answers, actor, ai_assigned)

    def complete_manual(self, task: Task, answers: dict, actor: str, ai_assigned: bool):
        return self.manual.complete(task, answers, actor, ai_assigned)

    def _finish(self, task: Task, answers: dict, actor: str, ai_assigned: bool):
        state = self.core.state
        before = {item.task_id: item for item in state.queue}
        event, _ = complete_task(state, task, answers, actor, ai_assigned, rng=self.core.identity_rng)
        state.completed += 1
        self._record_cycle(task)
        self.core.emit("task_completed", task_id=task.task_id, task=task.kind, actor=actor,
                       resource=task.assigned_resource,
                       cycle_s=round(self.core.elapsed_s - task.created_at_s, 2), result=event)
        self.manual._emit_child_tasks(before, task.task_id)
        state.last_event = event

    def _sample(self, category: str, actor: str, task_kind: str, task_id: str) -> float:
        low, mode, high = self.core.model[category][actor][task_kind]
        key = f"{self.core.seed}|{task_id}|{category}|{actor}".encode()
        seed = int.from_bytes(hashlib.sha256(key).digest()[:8], "big")
        return random.Random(seed).triangular(low, high, mode)

    def _record_cycle(self, task: Task):
        self.cycle_times.append(max(0, self.core.elapsed_s - task.created_at_s))
        self.completed_picks += task.kind == "PICK"
