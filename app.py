"""Desktop composition root — wires plugins via bootstrap.build_context()."""

from __future__ import annotations

import tkinter as tk

from app_ops import OpsMixin
from app_tasks import TaskMixin
from app_views import ViewsMixin
from app_session import SessionMixin
from bootstrap import build_context
from data import new_game_state
from operations_windows import OperationsWindows
from roles import Session
from simulation import ShiftRunner
from ui import GameUI


class SwarmApp(SessionMixin, ViewsMixin, OpsMixin, TaskMixin):
    """Thin shell: context + UI + session. Logic lives in mixins/packages."""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.ctx = build_context(enable_wms=True, enable_learning=True, enable_sim=True)
        self.store = self.ctx.audit
        self.wms = self.ctx.inventory
        self.wms_window = None
        self.learning = self.ctx.learning
        self.session = Session(users=self.store.load_users())
        self.state = new_game_state()
        self.run_history = self.store.load_shift_runs(limit=5)
        self.result_shown = True
        self.auto_mode = False
        self.runner = ShiftRunner(root, self.refresh, self.show_result)
        self.monitors = OperationsWindows(root)
        self.monitors.set_learning(self.learning)
        self.ui = GameUI(
            root, self.start, self.delivery, self.sort, self.choose_task, self.choose_system,
            self.configure_policy, self.charge_bots, self.show_activity,
            self.show_fleet, self.show_metrics, lambda: self._show_monitor("status"),
            show_management=self.show_management,
            start_auto=self.start_auto,
        )
        self.ui.learning = self.learning
        if hasattr(self.ui, "warehouse_view"):
            self.ui.warehouse_view.set_learning(self.learning)
        self._add_role_controls()
        self._require_login()
        self.refresh()

    def refresh(self):
        self.ui.refresh(self.state, self.choose_task)
        core = self.runner.core if self.runner.core and self.runner.core.state is self.state else None
        self.monitors.set_learning(self.learning)
        self.monitors.refresh(self.state, core)
        if hasattr(self, "session_label"):
            self.session_label.configure(text=f"Session: {self.session.label}")
