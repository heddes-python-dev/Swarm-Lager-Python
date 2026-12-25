import tkinter as tk
from tkinter import ttk


METRIC_LABELS = {
    "completed_tasks": "Abgeschlossene Aufträge",
    "queued_tasks": "Aufträge in der Warteschlange",
    "in_progress_tasks": "Laufende Aufträge",
    "tasks_per_minute": "Aufträge pro Minute",
    "p95_task_cycle_s": "P95-Durchlaufzeit (s)",
    "human_utilization": "Mitarbeitenden-Auslastung",
    "fleet_utilization": "Flottenauslastung",
    "estimated_energy_wh": "Geschätzte Energie (Wh)",
    "estimated_energy_wh_per_task": "Energie pro Auftrag (Wh)",
    "bot_failures": "Bot-Ausfälle",
    "robot_downtime_s": "Roboter-Ausfallzeit (s)",
    "modeled_mtbf_hours": "MTBF Modell (h)",
    "observed_mtbf_hours": "MTBF beobachtet (h)",
    "observed_mtbf_ci95_low_hours": "MTBF 95%-KI unten (h)",
    "observed_mtbf_ci95_high_hours": "MTBF 95%-KI oben (h)",
    "modeled_mttr_s": "MTTR Modell (s)",
    "observed_mttr_s": "MTTR beobachtet (s)",
    "mean_tbf_s": "Mittlere Zeit zw. Ausfällen (s)",
    "lambda_per_hour": "Ausfallrate λ (/h)",
    "availability": "Verfügbarkeit empirisch",
    "availability_model": "Verfügbarkeit Modell",
    "exposure_s": "Expositionszeit (s)",
    "relocations": "Umlagerungen",
    "active_reservations": "Aktive Verkehrsreservierungen",
}


class MetricsWindow(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Kennzahlen und Schichtanalyse")
        self.geometry("520x460")
        self.summary = ttk.Treeview(self, columns=("metric", "value"), show="headings")
        self.summary.heading("metric", text="Kennzahl")
        self.summary.heading("value", text="Aktueller Wert")
        self.summary.column("metric", width=300, anchor="w")
        self.summary.column("value", width=160, anchor="e")
        self.summary.pack(fill="both", expand=True, padx=12, pady=12)
        self.provenance = ttk.Label(self, text="Werte sind Schätzungen, sofern nicht kalibriert.")
        self.provenance.pack(anchor="w", padx=12, pady=(0, 12))

    def refresh(self, core):
        if core is None:
            return
        summary = core.summary()
        self.summary.delete(*self.summary.get_children())
        for key, label in METRIC_LABELS.items():
            value = summary.get(key)
            self.summary.insert("", "end", values=(label, "—" if value is None else value))
        self.provenance.configure(
            text=f"Modell: {summary['model']} · Evidenz: {summary['evidence']} · Seed: {summary['seed']}"
        )
