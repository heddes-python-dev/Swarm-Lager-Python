"""Shift, task and monitor operations for SwarmApp."""

from __future__ import annotations

from auto_policy import describe_auto, full_auto_policy
from data import new_game_state
from learning import ErrorEvent
from models import Task
from policy import capable_actor
from robots import available_bot
from results import shift_report
from settings_dialog import SettingsDialog
from systems import SYSTEMS
from workflow_dialog import WorkflowDialog


class OpsMixin:
    def start(self, auto: bool = False):
        if self._deny("start_shift") or self.state.running:
            return
        policy = full_auto_policy(self.state.policy) if auto else self.state.policy
        self.auto_mode = bool(auto)
        self.state = new_game_state(self.state.system_key)
        self.state.policy = policy
        self.state.seconds = policy.shift_minutes * 60
        self.result_shown = False
        self.runner.start(self.state, auto_humans=auto)
        self._subscribe_core_events()
        if auto:
            self.state.last_event = describe_auto()
        self.refresh()

    def start_auto(self):
        self.start(auto=True)

    def _subscribe_core_events(self):
        core = self.runner.core
        if core is None:
            return

        def on_event(event):
            kind, data = event.kind, event.data
            if kind == "bot_failure":
                self._record_learning(ErrorEvent(
                    time_s=event.time_s, kind="BOT_FAILURE", source="robot",
                    bot_id=data.get("actor"), detail=f"MTTR {data.get('mttr_s')}s", severity=3,
                ))
            elif kind == "fault_injected":
                self._record_learning(ErrorEvent(
                    time_s=event.time_s, kind=str(data.get("fault", "FAULT")),
                    source="system", bot_id=data.get("actor"),
                    detail=str(data.get("duration_s", "")), severity=2,
                ))
            elif kind == "task_dropped":
                self._record_learning(ErrorEvent(
                    time_s=event.time_s, kind="TASK_DROPPED", source="system",
                    task_kind=data.get("task"), detail=data.get("reason", ""), severity=4,
                ))

        core.events.subscribe(on_event)

    def delivery(self):
        if self._deny("delivery"):
            return
        if self.state.running and not self.state.active_workflow:
            self.runner.add_task("RECEIVE")
            self.refresh()

    def choose_system(self, name: str):
        if self._deny("choose_system") or self.state.running:
            return
        key = next(k for k, p in SYSTEMS.items() if p.name == name)
        policy = self.state.policy
        self.runner.stop()
        self.state = new_game_state(key)
        self.state.policy = policy
        self.state.seconds = policy.shift_minutes * 60
        self.refresh()

    def configure_policy(self):
        if self._deny("configure_policy") or self.state.running:
            return
        dialog = SettingsDialog(self.root, self.state.policy)
        if dialog.result is not None:
            delta = self.learning.suggested_autonomy_delta()
            self.state.policy = dialog.result
            if delta < 0:
                self.state.last_event = (
                    f"Rollen gespeichert. Lernhinweis: Autonomie {delta} %-Punkte "
                    f"(aktuell {dialog.result.autonomy}%)."
                )
            self.state.seconds = dialog.result.shift_minutes * 60
            self.refresh()

    def charge_bots(self):
        if self._deny("charge_bots"):
            return
        if self.state.running and not self.state.active_workflow:
            self.state.last_event = self.runner.manual_charge()
            self.refresh()

    def sort(self):
        if self._deny("rebalance"):
            return
        if not self.state.running or self.state.active_workflow:
            return
        if not (self.state.policy.robot_roles["RELOCATION"] and self.state.policy.robot_roles["TRANSPORT"]):
            return
        if not available_bot(self.state):
            self.state.last_event = "Umlagerung nicht möglich: kein Bot verfügbar."
        else:
            candidate = self.runner.rebalance(self.state)
            if candidate is None:
                self.state.last_event = "Keine sinnvolle Umlagerung nötig."
            else:
                self.state.last_event = self.runner.relocate(candidate)
        self.refresh()
