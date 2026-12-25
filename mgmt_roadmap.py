"""Roadmap tab for management console."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

ROADMAP = [
    ("LIVE", "Simulation als Single Source of Truth", "Kern"),
    ("LIVE", "Rollen & PIN-Session", "Sicherheit"),
    ("LIVE", "SQLite Persistenz + Audit", "Daten"),
    ("LIVE", "KI-Lernphasen (OBSERVE→STABILIZE)", "KI"),
    ("LIVE", "Fault-Injection & MTBF-Statistik", "Zuverlässigkeit"),
    ("LIVE", "Soll/Ist-Abgleich", "Qualität"),
    ("DEMO", "Hardware-Adapter (Mock) MOVE/LIFT/ACK", "HIL"),
    ("PLAN", "Serial/MQTT echte Bot-Brücke", "HIL"),
    ("PLAN", "RFID/QR Port-Rückkanal", "HIL"),
    ("PLAN", "Multi-Tisch 5×5 / 2 Ebenen Digital Twin", "HIL"),
    ("PLAN", "ERP/WMS-Schnittstelle (REST)", "Integration"),
    ("PLAN", "Schichtplanung & Personal-Roster", "Personal"),
    ("PLAN", "Predictive Maintenance (ML)", "KI"),
    ("PLAN", "3D Web-Viewer (Three.js)", "Visualisierung"),
    ("PLAN", "Mehrlager / Multi-Site", "Skalierung"),
    ("PLAN", "Energie-Optimierer (Peak-Shaving)", "Nachhaltigkeit"),
]


def build_roadmap(frame: tk.Frame) -> tk.Canvas:
    canvas = tk.Canvas(frame, bg="#0b1526", highlightthickness=0)
    scroll = ttk.Scrollbar(frame, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=scroll.set)
    scroll.pack(side="right", fill="y")
    canvas.pack(side="left", fill="both", expand=True)
    inner = tk.Frame(canvas, bg="#0b1526")
    canvas.create_window((0, 0), window=inner, anchor="nw")
    tk.Label(
        inner, text="Roadmap – LIVE · DEMO · GEPLANT",
        fg="#35e0c1", bg="#0b1526", font=("Segoe UI", 12, "bold"),
    ).pack(anchor="w", padx=12, pady=10)
    colors = {"LIVE": "#35e0c1", "DEMO": "#ffc857", "PLAN": "#5dade2"}
    labels = {"LIVE": "Produktiv in der App", "DEMO": "Simuliert / Mock", "PLAN": "Zukunftsvision"}
    for status, title, domain in ROADMAP:
        row = tk.Frame(inner, bg="#142536", padx=10, pady=8)
        row.pack(fill="x", padx=12, pady=3)
        tk.Label(
            row, text=status, width=6, fg="#0b1526", bg=colors[status],
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left", padx=(0, 10))
        tk.Label(row, text=title, fg="#edf5f7", bg="#142536",
                 font=("Segoe UI", 10)).pack(side="left")
        tk.Label(row, text=domain, fg="#8aa0b3", bg="#142536",
                 font=("Segoe UI", 9)).pack(side="right")
    legend = tk.Frame(inner, bg="#0b1526")
    legend.pack(fill="x", padx=12, pady=12)
    for k, col in colors.items():
        tk.Label(
            legend, text=f"  {k}: {labels[k]}  ", fg="#0b1526", bg=col,
            font=("Segoe UI", 8, "bold"),
        ).pack(side="left", padx=4)
    inner.update_idletasks()
    canvas.configure(scrollregion=canvas.bbox("all"))
    return canvas
