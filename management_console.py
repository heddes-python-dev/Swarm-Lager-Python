"""Systemverwaltung shell — painters & roadmap are separate modules."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from mgmt_paints import PAINTERS
from mgmt_roadmap import build_roadmap


class ManagementConsole(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Swarm Lager · Systemverwaltung")
        self.geometry("980x640")
        self.minsize(820, 520)
        self.configure(bg="#0b1526")
        self.state = None
        self.core = None
        self.learning = None

        tk.Label(
            self, text="SYSTEMVERWALTUNG · LEITSTAND & ZUKUNFT",
            fg="#35e0c1", bg="#0b1526", font=("Segoe UI", 14, "bold"),
        ).pack(anchor="w", padx=12, pady=(12, 4))

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=8)
        self.tabs = {}
        for key, title in (
            ("overview", "Übersicht"), ("heatmap", "Bestand-Heatmap"),
            ("throughput", "Durchsatz"), ("energy", "Energie & Laden"),
            ("traffic", "Verkehr"), ("funnel", "Auftrags-Trichter"),
            ("twin", "Digital Twin / HIL"), ("roadmap", "Roadmap"),
            ("errors", "Fehler-Timeline"),
        ):
            frame = tk.Frame(self.notebook, bg="#0b1526")
            self.notebook.add(frame, text=title)
            self.tabs[key] = frame
            if key == "roadmap":
                self.c_roadmap = build_roadmap(frame)
            else:
                canvas = tk.Canvas(frame, bg="#0b1526", highlightthickness=0)
                canvas.pack(fill="both", expand=True)
                canvas.bind("<Configure>", lambda e, k=key: self._paint(k))
                setattr(self, f"c_{key}", canvas)

    def set_learning(self, learning) -> None:
        self.learning = learning

    def refresh(self, state, core) -> None:
        self.state = state
        self.core = core
        for key in self.tabs:
            if key != "roadmap":
                self._paint(key)

    def _paint(self, key: str) -> None:
        canvas = getattr(self, f"c_{key}", None)
        painter = PAINTERS.get(key)
        if canvas is None or self.state is None or painter is None:
            return
        canvas.delete("all")
        w, h = canvas.winfo_width(), canvas.winfo_height()
        if w < 40 or h < 40:
            return
        painter(canvas, w, h, self.state, self.learning, self.core)
