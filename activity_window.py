import tkinter as tk
from tkinter import ttk

from data import TASK_LABELS


EVENT_LABELS = {
    "shift_started": "Schicht gestartet", "shift_finished": "Schicht beendet",
    "task_arrived": "Auftrag eingegangen", "task_assigned": "Auftrag zugewiesen",
    "task_started": "Arbeit begonnen", "task_completed": "Arbeit abgeschlossen",
    "task_cancelled": "Aufgabe abgebrochen", "task_dropped": "Auftrag verworfen",
    "bot_dispatched": "Bot disponiert", "bot_arrived": "Bot angekommen",
    "traffic_reservation": "Route reserviert",
    "bot_failure": "Bot-Ausfall", "bot_repaired": "Bot repariert",
    "charging_started": "Laden begonnen", "charging_finished": "Laden beendet",
    "charge_waiting": "Ladefreigabe benötigt",
    "manual_charge_requested": "Manuelle Ladefreigabe", "relocation": "KI-Umlagerung",
    "relocation_started": "Umlagerung begonnen", "relocation_completed": "Umlagerung abgeschlossen",
    "relocation_cancelled": "Umlagerung abgebrochen", "ai_recommendation": "KI-Empfehlung",
    "bot_event": "Bot-Ereignis",
}


class ActivityWindow(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Ablaufprotokoll – Wer macht was?")
        self.geometry("1050x500")
        self.bus = None
        self.last_count = 0
        columns = ("time", "action", "actor", "task", "details")
        self.table = ttk.Treeview(self, columns=columns, show="headings")
        for name, title, width in (
            ("time", "Sim-Zeit", 90), ("action", "Ereignis", 180),
            ("actor", "Akteur / Ressource", 150), ("task", "Auftrag", 140),
            ("details", "Details", 470),
        ):
            self.table.heading(name, text=title)
            self.table.column(name, width=width, anchor="w")
        scroll = ttk.Scrollbar(self, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        self.table.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

    def refresh(self, core):
        if core is None:
            return
        bus = core.events
        if bus is not self.bus:
            self.bus, self.last_count = bus, 0
            self.table.delete(*self.table.get_children())
        for event in bus.history[self.last_count:]:
            self._add(event)
        self.last_count = len(bus.history)

    def _add(self, event):
        data = event.data
        seconds = event.time_s
        clock = f"{int(seconds // 60):02d}:{seconds % 60:06.3f}"
        resource = data.get("resource") or data.get("actor") or data.get("bot", "—")
        actor_kind = data.get("actor")
        actor = (f"Mitarbeitende · {resource}" if actor_kind == "human"
                 else str(resource) if actor_kind == "robot" else str(resource))
        task = TASK_LABELS.get(data.get("task"), data.get("task", "—"))
        details = ", ".join(f"{key}={value}" for key, value in data.items()
                            if key not in {"actor", "resource", "task", "task_id", "seed"})
        self.table.insert("", "end", values=(
            clock, EVENT_LABELS.get(event.kind, event.kind), actor, task, details,
        ))
        self.table.yview_moveto(1)
