"""Task workflow and shift result handlers."""

from __future__ import annotations

from learning import ErrorEvent
from models import Task
from policy import capable_actor
from robots import available_bot
from results import shift_report
from systems import SYSTEMS
from workflow_dialog import WorkflowDialog


class TaskMixin:
    def choose_task(self, task: Task):
        if self._deny("work_task") or not self.state.running or self.state.active_workflow:
            return
        actor = task.assigned_actor or capable_actor(self.state, task, SYSTEMS[self.state.system_key])
        if actor is None:
            self.state.last_event = "Kein Mensch und keine Roboterfähigkeit zugewiesen."
            self.refresh()
            return
        if actor == "human" and self.state.human_busy:
            self.state.last_event = "Mitarbeitende noch beschäftigt."
            self.refresh()
            return
        if (actor == "robot" or task.kind == "PICK") and not available_bot(self.state):
            self.state.last_event = "Kein Bot verfügbar."
            self.refresh()
            return
        self.state.active_workflow = True
        try:
            self.runner.begin_manual(task, actor)
            self.refresh()
            dialog = WorkflowDialog(self.root, self.state, task)
        finally:
            self.state.active_workflow = False
            self.refresh()
        if self.state.running and dialog.result is not None:
            self._learn_from_workflow(task, dialog.result)
            self.state.queue = [q for q in self.state.queue if q.task_id != task.task_id]
            event, _ = self.runner.complete_manual(
                task, dialog.result, actor=actor, ai_assigned=task.assigned_by_ai,
            )
            self.state.last_event = event
        elif self.state.running:
            self.runner.cancel_manual(task)
            self.state.last_event = f"{task.kind} bleibt in der Warteschlange."
            self._record_learning(ErrorEvent(
                time_s=self.state.sim_time_s, kind="WORKFLOW_ABORT", source="human",
                task_kind=task.kind, severity=1,
            ))
        elif not self.state.running:
            self.show_result()
        self.refresh()

    def _learn_from_workflow(self, task: Task, answers: dict) -> None:
        for key, value in (answers or {}).items():
            text = str(value).lower()
            if text in {"fehler", "error", "n/a", "falsch"}:
                self._record_learning(ErrorEvent(
                    time_s=self.state.sim_time_s, kind="PROCESS_ERROR", source="human",
                    task_kind=task.kind, detail=f"{key}={value}", severity=3,
                ))

    def show_result(self):
        if self.result_shown or self.state.running or self.state.active_workflow:
            return
        self.result_shown = True
        record, message = shift_report(self.state, self.run_history)
        if self.state.missed == 0:
            self.learning.note_success(self.state.sim_time_s)
        message += (
            f"\n\nKI-Lernphase: {self.learning.phase_label()} "
            f"({self.learning.phase_progress:.0f}%)"
        )
        if self.learning.hints:
            message += "\n- " + "\n- ".join(self.learning.hints[:3])
            delta = self.learning.suggested_autonomy_delta()
            if delta:
                message += f"\nEmpfohlene Autonomie-Anpassung: {delta:+d} %-Punkte"
        uid = self.session.user.user_id if self.session.user else None
        self.store.save_shift_run(record, user_id=uid)
        self.store.audit(
            "shift_finished", uid,
            f"score={record.get('score')};phase={self.learning.phase.value}",
        )
        self.run_history.append(record)
        self.run_history = self.run_history[-5:]
        from tkinter import messagebox
        messagebox.showinfo("Schicht ausgewertet", message, parent=self.root)
