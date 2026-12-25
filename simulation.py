import time
import tkinter as tk

from models import GameState, Task
from sim_core.core import SimulationCore
from sim_core.events import EventBus
from warehouse import preview_rebalance


class ShiftRunner:
    def __init__(self, root: tk.Tk, on_update, on_finish):
        self.root = root
        self.on_update = on_update
        self.on_finish = on_finish
        self.core = None
        self.timer_id = None
        self.last_wall_time = 0.0
        self.last_rendered_second = 0

    def start(self, state: GameState, auto_humans: bool = False):
        self.stop()
        self.core = SimulationCore(
            state, seed=state.policy.seed, events=EventBus(), auto_humans=auto_humans,
        )
        self.core.start()
        self.last_wall_time = time.monotonic()
        self.last_rendered_second = 0
        self._schedule_tick()

    def stop(self):
        if self.timer_id is not None:
            self.root.after_cancel(self.timer_id)
        self.timer_id = None

    def add_task(self, kind: str):
        if self.core is None:
            raise RuntimeError("SimulationCore has not been started")
        return self.core.add_task(kind, origin="manual")

    def complete_manual(self, task: Task, answers: dict, actor: str, ai_assigned: bool = False):
        if self.core is None:
            raise RuntimeError("SimulationCore has not been started")
        return self.core.complete_manual(task, answers, actor, ai_assigned)

    def begin_manual(self, task: Task, actor: str):
        if self.core is None:
            raise RuntimeError("SimulationCore has not been started")
        self.core.begin_manual(task, actor)

    def cancel_manual(self, task: Task):
        if self.core is None:
            raise RuntimeError("SimulationCore has not been started")
        self.core.cancel_manual(task)

    def manual_charge(self):
        if self.core is None:
            return "SimulationCore has not been started"
        return self.core.manual_charge()

    def relocate(self, candidate: dict):
        if self.core is None:
            raise RuntimeError("SimulationCore has not been started")
        return self.core.relocate(candidate)

    def rebalance(self, state: GameState) -> dict | None:
        return preview_rebalance(state, self.core.model if self.core else None)

    def _tick(self):
        self.timer_id = None
        if self.core is None or not self.core.state.running:
            return
        now = time.monotonic()
        self.core.advance(max(0, now - self.last_wall_time))
        self.last_wall_time = now
        if self.core.elapsed_s != self.last_rendered_second:
            self.last_rendered_second = self.core.elapsed_s
            self.on_update()
        if self.core.state.running:
            self._schedule_tick()
        else:
            self.on_finish()

    def _schedule_tick(self):
        if self.core is None:
            raise RuntimeError("SimulationCore has not been started")
        delay_ms = max(1, round(self.core.time_step * 1000))
        self.timer_id = self.root.after(delay_ms, self._tick)
