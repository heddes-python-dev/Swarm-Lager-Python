"""Simple login dialog for role-based access."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from roles import DEFAULT_USERS, ROLE_LABELS, Session


class LoginDialog(tk.Toplevel):
    def __init__(self, parent, session: Session):
        super().__init__(parent)
        self.session = session
        self.result = False
        self.title("Anmeldung – Swarm Lager")
        self.geometry("420x280")
        self.resizable(False, False)
        self.configure(bg="#0b1526")
        self.transient(parent)
        self.grab_set()

        tk.Label(
            self, text="Swarm Lager – Anmeldung", fg="#35e0c1", bg="#0b1526",
            font=("Segoe UI", 14, "bold"),
        ).pack(pady=(18, 8))

        frame = tk.Frame(self, bg="#111e31", padx=16, pady=12)
        frame.pack(fill="both", expand=True, padx=16, pady=8)

        tk.Label(frame, text="Benutzer", fg="#aab9ca", bg="#111e31").grid(row=0, column=0, sticky="w")
        self.user_var = tk.StringVar(value=DEFAULT_USERS[0].user_id)
        users = [f"{u.user_id} – {u.display_name} ({ROLE_LABELS[u.role]})" for u in session.users]
        self.user_ids = [u.user_id for u in session.users]
        self.combo = ttk.Combobox(frame, values=users, state="readonly", width=36)
        self.combo.current(0)
        self.combo.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(2, 10))

        tk.Label(frame, text="PIN (Demo)", fg="#aab9ca", bg="#111e31").grid(row=2, column=0, sticky="w")
        self.pin_var = tk.StringVar()
        entry = tk.Entry(frame, textvariable=self.pin_var, show="*", width=24)
        entry.grid(row=3, column=0, sticky="w", pady=(2, 10))
        entry.bind("<Return>", lambda _e: self._ok())

        hint = tk.Label(
            frame,
            text="Demo-PINs: Admin 1234 · Alex 1111 · Sam 2222",
            fg="#6b7c8f", bg="#111e31", font=("Segoe UI", 9),
        )
        hint.grid(row=4, column=0, columnspan=2, sticky="w")

        btn = tk.Frame(self, bg="#0b1526")
        btn.pack(fill="x", pady=12)
        tk.Button(btn, text="Anmelden", command=self._ok, width=12).pack(side="right", padx=16)
        tk.Button(btn, text="Abbrechen", command=self._cancel, width=12).pack(side="right")

        self.protocol("WM_DELETE_WINDOW", self._cancel)
        entry.focus_set()
        self.wait_window(self)

    def _ok(self):
        idx = self.combo.current()
        user_id = self.user_ids[idx] if idx >= 0 else ""
        if self.session.login(user_id, self.pin_var.get().strip()):
            self.result = True
            self.destroy()
        else:
            messagebox.showerror("Anmeldung", "PIN falsch.", parent=self)

    def _cancel(self):
        self.result = False
        self.destroy()
