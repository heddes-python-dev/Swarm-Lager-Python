"""Soll/Ist status window – uses soll_ist.compare for all domains."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from soll_ist import compare


class StateWindow(tk.Toplevel):
    DOMAINS = ("Mensch", "Robotik", "KI", "Durchsatz", "Lernen")

    def __init__(self, parent):
        super().__init__(parent)
        self.title("Soll-/Ist-Zustandskontrolle")
        self.geometry("1050x560")
        self.cards = {}
        self.event_bus = None
        self.event_count = 0
        self.recommendation_count = 0
        self.learning = None
        for area in self.DOMAINS:
            card = ttk.LabelFrame(self, text=area, padding=8)
            card.pack(fill="x", padx=12, pady=4)
            labels = []
            for name in ("Soll", "Ist", "Kontrolle"):
                label = ttk.Label(card, text=f"{name}: —", wraplength=1000, justify="left")
                label.pack(anchor="w", fill="x", pady=1)
                labels.append((name, label))
            self.cards[area] = labels

    def set_learning(self, learning) -> None:
        self.learning = learning

    def refresh(self, state, core):
        bus = core.events if core else None
        if bus is not self.event_bus:
            self.event_bus, self.event_count, self.recommendation_count = bus, 0, 0
        if bus:
            new_events = bus.history[self.event_count:]
            self.recommendation_count += sum(
                event.kind == "ai_recommendation" for event in new_events
            )
            self.event_count = len(bus.history)
        rows = compare(state, core, self.recommendation_count, self.learning)
        shown = {area for area, *_ in rows}
        for area, target, actual, signal in rows:
            for (name, label), text in zip(self.cards[area], (target, actual, signal)):
                label.configure(text=f"{name}: {text}")
        for area in self.DOMAINS:
            if area not in shown:
                for _, label in self.cards[area]:
                    label.configure(text="—")
