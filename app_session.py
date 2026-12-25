"""Session, login and permission helpers for SwarmApp."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox

from learning import ErrorEvent
from login_dialog import LoginDialog


class SessionMixin:
    def _add_role_controls(self):
        self.session_label = tk.Label(
            self.root, text="", anchor="w", bg="#111e31", fg="#aab9ca", padx=14, pady=4,
        )
        self.session_label.pack(fill="x", padx=12, pady=(0, 4))
        extra = tk.Frame(self.root, bg="#0b1526")
        extra.pack(fill="x", padx=12, pady=(0, 6))
        tk.Button(extra, text="ANMELDEN", command=self._require_login).pack(side="left", padx=2)
        if self.ctx.has("wms"):
            tk.Button(extra, text="LAGER / WMS", command=self.show_wms).pack(side="left", padx=2)
        tk.Button(extra, text="LERNEN", command=self.show_learning).pack(side="left", padx=2)
        tk.Button(extra, text="FEHLER MELDEN", command=self.report_human_error).pack(side="left", padx=2)
        tk.Button(extra, text="ABMELDEN", command=self._logout).pack(side="left", padx=2)

    def _require_login(self):
        dialog = LoginDialog(self.root, self.session)
        if dialog.result and self.session.user:
            self.store.audit("login", self.session.user.user_id)
            self.state.last_event = f"Angemeldet als {self.session.label}."
        elif self.session.user is None:
            self.state.last_event = "Nicht angemeldet – eingeschränkte Funktionen."
        self.refresh()

    def _logout(self):
        uid = self.session.user.user_id if self.session.user else None
        self.session.logout()
        if uid:
            self.store.audit("logout", uid)
        self.state.last_event = "Abgemeldet."
        self.refresh()

    def _record_learning(self, event: ErrorEvent) -> None:
        self.learning.record(event)
        self.store.save_learning_event(event)

    def _deny(self, permission: str) -> bool:
        if self.session.can(permission):
            return False
        messagebox.showwarning(
            "Berechtigung",
            f"Aktion „{permission}“ erfordert eine passende Rolle.\n"
            f"Aktuell: {self.session.label}",
            parent=self.root,
        )
        return True

    def report_human_error(self):
        if not self.session.user:
            self._deny("work_task")
            return
        self._record_learning(ErrorEvent(
            time_s=self.state.sim_time_s, kind="MANUAL_REPORT", source="human",
            detail=f"Gemeldet von {self.session.user.display_name}", severity=2,
        ))
        self.store.audit("error_report", self.session.user.user_id, "MANUAL_REPORT")
        self.state.last_event = "Fehler gemeldet – gespeichert in SQLite + Lernmodul."
        self.refresh()
