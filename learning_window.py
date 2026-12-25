"""Window: learning from errors – events and policy hints."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk


class LearningWindow(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Lernen aus Fehlern")
        self.geometry("640x420")
        self.configure(bg="#0b1526")

        tk.Label(
            self, text="KI-Lernphasen · Fehlergedächtnis & Hinweise", fg="#35e0c1", bg="#0b1526",
            font=("Segoe UI", 13, "bold"),
        ).pack(anchor="w", padx=12, pady=(12, 4))

        self.summary = ttk.Treeview(self, columns=("k", "v"), show="headings", height=8)
        self.summary.heading("k", text="Kennzahl / Hinweis")
        self.summary.heading("v", text="Wert")
        self.summary.column("k", width=280)
        self.summary.column("v", width=320)
        self.summary.pack(fill="x", padx=12, pady=6)

        tk.Label(self, text="Letzte Ereignisse", fg="#aab9ca", bg="#0b1526").pack(anchor="w", padx=12)
        self.events = ttk.Treeview(
            self, columns=("t", "kind", "src", "detail"), show="headings", height=10,
        )
        for col, title, w in (
            ("t", "Zeit (s)", 70), ("kind", "Art", 120),
            ("src", "Quelle", 80), ("detail", "Detail", 320),
        ):
            self.events.heading(col, text=title)
            self.events.column(col, width=w, anchor="w")
        self.events.pack(fill="both", expand=True, padx=12, pady=(4, 12))

    def refresh(self, learning) -> None:
        self.summary.delete(*self.summary.get_children())
        if learning is None:
            return
        for k, v in learning.summary_rows():
            self.summary.insert("", "end", values=(k, v))
        self.events.delete(*self.events.get_children())
        for e in learning.events[-30:]:
            self.events.insert(
                "", "end",
                values=(e.time_s, e.kind, e.source, (e.detail or "")[:60]),
            )
