import math
import random

from engine import add_task
from models import GameState
from sim_core.config import default_model, validate_model
from sim_core.dispatcher import PolicyDispatcher
from sim_core.events import EventBus
from sim_core.fault_injection import FaultInjector
from sim_core.fleet import FleetManager
from sim_core.hardware_adapter import HardwareAdapter
from sim_core.work import WorkScheduler


class SimulationCore:
    def __init__(self, state: GameState, seed: int | None = None, model: dict | None = None,
                 events: EventBus | None = None, auto_humans: bool = False,
                 hardware: HardwareAdapter | None = None):
        self.state = state
        self.seed = state.policy.seed if seed is None else seed
        self.rng = random.Random(self.seed)
        self.order_rng = random.Random(self.seed)
        self.identity_rng = random.Random(self.seed ^ 0x9E3779B9)
        self.failure_rng = random.Random(self.seed ^ 0xC0FFEE)
        self.model = default_model() if model is None else model
        validate_model(self.model)
        self.events = events if events is not None else EventBus()
        self.auto_humans = auto_humans
        self.hardware = hardware
        self.time_step = float(self.model["clock"]["time_step_seconds"])
        if self.time_step <= 0 or self.time_step > 1 or abs(round(1 / self.time_step) * self.time_step - 1) > 1e-9:
            raise ValueError("Simulation time step must divide one second and be no larger than one")
        self.sim_time_s = 0.0
        self.elapsed_s = 0
        self.accumulator = 0.0
        self.next_second_s = 1.0
        self.next_order_s = float(state.policy.order_interval)
        self.human_busy_seconds = 0
        self.robot_busy_seconds = 0
        self.failure_seconds = 0
        self.fleet = FleetManager(self)
        self.work = WorkScheduler(self)
        self.dispatcher = PolicyDispatcher(self)
        self.faults = FaultInjector(self)
        if self.hardware is not None:
            self.hardware.on_telemetry(self._on_hw_telemetry)

    def _on_hw_telemetry(self, telem):
        """Bridge hardware telemetry into the event bus (simulation stays master)."""
        payload = telem.to_dict()
        payload.pop("kind", None)
        self._emit("hw_telemetry", hw_kind=telem.kind, **payload)

    def start(self):
        if self.state.running:
            raise RuntimeError("SimulationCore.start() called while a shift is already running")
        self.state.running = True
        self.state.seconds = self.state.policy.shift_minutes * 60
        self.state.last_event = "Schicht gestartet. Simulation läuft mit festem Zeitschritt."
        self._emit("shift_started", system=self.state.system_key,
                   model=self.model["name"], auto_humans=self.auto_humans)
        for kind in ("PICK", "QC", "RECEIVE"):
            self.add_task(kind, origin="initial")

    def add_task(self, kind: str | None = None, origin: str = "manual"):
        prior = {task.task_id: task for task in self.state.queue}
        missed = self.state.missed
        task = add_task(self.state, kind, self.order_rng)
        if self.state.missed > missed:
            dropped = next((item for task_id, item in prior.items()
                            if task_id not in {queued.task_id for queued in self.state.queue}), None)
            if dropped:
                self._emit("task_dropped", task_id=dropped.task_id, task=dropped.kind,
                           reason="queue_capacity")
        if task:
            self._emit("task_arrived", task_id=task.task_id, task=task.kind,
                       sku=task.sku, qty=task.qty, source=origin)
        return task

    def complete_manual(self, task, answers, actor: str, ai_assigned: bool = False):
        event, target = self.work.complete_manual(task, answers, actor, ai_assigned)
        self.state.last_event = event
        return event, target

    def begin_manual(self, task, actor: str):
        self.work.begin_manual(task, actor)
        self.state.last_event = f"{task.kind} manuell gestartet durch {task.assigned_resource}."

    def cancel_manual(self, task):
        if task.assigned_actor == "human":
            self.state.human_busy = 0
        self._emit("task_cancelled", task_id=task.task_id, task=task.kind,
                   resource=task.assigned_resource, reason="user_cancelled")

    def manual_charge(self):
        return self.fleet.manual_charge()

    def relocate(self, candidate: dict) -> str:
        return self.fleet.relocate(candidate)

    def advance(self, dt: float) -> bool:
        if not math.isfinite(dt) or dt < 0:
            raise ValueError("dt must be finite and not negative")
        self.accumulator += dt
        while self.accumulator + 1e-9 >= self.time_step and self.state.running:
            self.accumulator = max(0, self.accumulator - self.time_step)
            self._fixed_step()
        return self.state.running

    def run(self):
        if not self.state.running:
            self.start()
        while self.state.running:
            self.advance(self.time_step)
        return self.summary()

    def summary(self) -> dict:
        from sim_core.metrics import summarize

        return summarize(self)

    def inject_fault(self, kind: str, bot_id: str | None = None,
                     duration_s: float = 30.0, **extra):
        """Public API for UI / demos / tests. See sim_core.fault_injection.FaultKind."""
        return self.faults.inject(kind, bot_id=bot_id, duration_s=duration_s, **extra)

    def clear_faults(self, kind: str | None = None, bot_id: str | None = None) -> int:
        return self.faults.clear(kind=kind, bot_id=bot_id)

    def _fixed_step(self):
        self.sim_time_s = round(self.sim_time_s + self.time_step, 9)
        self.state.sim_time_s = self.sim_time_s
        if self.hardware is not None:
            self.hardware.tick(self.sim_time_s)
        self.faults.tick(self.sim_time_s)
        if self.sim_time_s + 1e-9 < self.next_second_s:
            return
        self.elapsed_s += 1
        self.next_second_s += 1
        self.state.seconds -= 1
        self.robot_busy_seconds += sum(bot.busy > 0 for bot in self.state.bots)
        self.fleet.tick()
        self.human_busy_seconds += int(self.state.human_busy > 0)
        self.state.human_busy = max(0, self.state.human_busy - 1)
        self.work.complete_due()
        if self.state.seconds <= 0:
            self.state.running = False
            self.state.last_event = "Schicht beendet."
            self._emit("shift_finished", summary=self.summary())
            return
        self.dispatcher.arrive_orders()
        self.state.slotting_cooldown = max(0, self.state.slotting_cooldown - 1)
        self.state.recommendation_cooldown = max(0, self.state.recommendation_cooldown - 1)
        self.dispatcher.run_policy()

    def _emit(self, kind: str, **data):
        self.events.publish(self.sim_time_s, kind, seed=self.seed, **data)

    def emit(self, kind: str, **data):
        self._emit(kind, **data)
