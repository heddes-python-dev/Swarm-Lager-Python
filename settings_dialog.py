import tkinter as tk
from tkinter import messagebox, ttk

from models import Policy
from policy import AI_FEATURE_LABELS, HUMAN_ROLE_LABELS, ROBOT_ROLE_LABELS


class SettingsDialog(tk.Toplevel):
    def __init__(self, parent, current: Policy):
        super().__init__(parent)
        self.title("Simulationsregeln")
        self.geometry("650x610")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.result = None
        self.source = current
        self.human_vars = {}
        self.robot_vars = {}
        self.ai_vars = {}
        self.autonomy = tk.IntVar(value=current.autonomy)
        self.interval = tk.IntVar(value=current.order_interval)
        self.duration = tk.IntVar(value=current.shift_minutes)
        self.seed = tk.IntVar(value=current.seed)
        self._build()
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.wait_window(self)

    def _build(self):
        ttk.Label(self, text="Wer übernimmt welche Arbeit?").pack(anchor="w", padx=16, pady=(12, 2))
        ttk.Label(self, text="Diese Regeln gelten für die ganze nächste Schicht.").pack(anchor="w", padx=16)
        tabs = ttk.Notebook(self)
        tabs.pack(fill="both", expand=True, padx=12, pady=10)
        human = ttk.Frame(tabs, padding=12)
        robots = ttk.Frame(tabs, padding=12)
        ai = ttk.Frame(tabs, padding=12)
        tabs.add(human, text="Mensch")
        tabs.add(robots, text="Robotik")
        tabs.add(ai, text="KI & Szenario")
        self._checklist(human, "Menschliche Aufgaben", HUMAN_ROLE_LABELS, self.source.human_roles, self.human_vars)
        self._checklist(robots, "Robotische Fähigkeiten", ROBOT_ROLE_LABELS, self.source.robot_roles, self.robot_vars)
        ttk.Label(
            robots, text="PORT_PICK und PACK_ARM sind nur in Systemprofilen mit Greifarm verfügbar.",
            wraplength=520,
        ).pack(anchor="w", pady=(12, 0))
        self._build_ai(ai)
        buttons = ttk.Frame(self)
        buttons.pack(fill="x", padx=12, pady=(0, 12))
        ttk.Button(buttons, text="Abbrechen", command=self.destroy).pack(side="right")
        ttk.Button(buttons, text="Einstellungen übernehmen", command=self._save).pack(side="right", padx=8)

    def _checklist(self, parent, heading, labels, values, variables):
        ttk.Label(parent, text=heading, font=("TkDefaultFont", 11, "bold")).pack(anchor="w", pady=(0, 8))
        for key, label in labels.items():
            variable = tk.BooleanVar(value=values.get(key, False))
            ttk.Checkbutton(parent, text=label, variable=variable).pack(anchor="w", pady=3)
            variables[key] = variable

    def _build_ai(self, parent):
        ttk.Label(parent, text="KI-Autonomie", font=("TkDefaultFont", 11, "bold")).pack(anchor="w")
        ttk.Label(parent, text="0–24: Empfehlungen · 25–74: Assistenz · 75–100: automatische Zuweisung").pack(anchor="w", pady=4)
        tk.Scale(parent, from_=0, to=100, orient="horizontal", variable=self.autonomy,
                 resolution=5, length=450).pack(anchor="w", pady=(0, 10))
        ttk.Label(parent, text="KI-Funktionen").pack(anchor="w", pady=(0, 4))
        for key, label in AI_FEATURE_LABELS.items():
            variable = tk.BooleanVar(value=self.source.ai_features.get(key, False))
            ttk.Checkbutton(parent, text=label, variable=variable).pack(anchor="w", pady=2)
            self.ai_vars[key] = variable
        row = ttk.Frame(parent)
        row.pack(anchor="w", pady=(12, 0))
        ttk.Label(row, text="Neue Aufträge alle").pack(side="left")
        ttk.Spinbox(row, from_=4, to=20, increment=1, textvariable=self.interval, width=5).pack(side="left", padx=6)
        ttk.Label(row, text="Sekunden (höher = ruhigere Schicht)").pack(side="left")
        duration = ttk.Frame(parent)
        duration.pack(anchor="w", pady=(8, 0))
        ttk.Label(duration, text="Schichtdauer in Minuten").pack(side="left")
        ttk.Spinbox(duration, from_=1, to=10, increment=1, textvariable=self.duration, width=5).pack(side="left", padx=6)
        seed = ttk.Frame(parent)
        seed.pack(anchor="w", pady=(8, 0))
        ttk.Label(seed, text="Zufalls-Seed").pack(side="left")
        ttk.Spinbox(seed, from_=0, to=2147483647, textvariable=self.seed, width=12).pack(side="left", padx=6)

    def _save(self):
        try:
            interval = self.interval.get()
            duration = self.duration.get()
            seed = self.seed.get()
        except tk.TclError:
            messagebox.showerror("Ungültige Eingabe", "Bitte gültige Zahlen für Auftragsintervall und Schichtdauer eingeben.", parent=self)
            return
        if not 4 <= interval <= 20 or not 1 <= duration <= 10 or not 0 <= seed <= 2147483647:
            messagebox.showerror(
                "Ungültige Eingabe", "Auftragsintervall: 4–20 s; Schichtdauer: 1–10 Min.; Seed: 0–2147483647.",
                parent=self,
            )
            return
        self.result = Policy(
            human_roles={key: variable.get() for key, variable in self.human_vars.items()},
            robot_roles={key: variable.get() for key, variable in self.robot_vars.items()},
            ai_features={key: variable.get() for key, variable in self.ai_vars.items()},
            autonomy=self.autonomy.get(),
            order_interval=interval,
            shift_minutes=duration,
            seed=seed,
        )
        self.destroy()
