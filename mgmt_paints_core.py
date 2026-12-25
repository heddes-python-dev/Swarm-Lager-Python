"""Canvas painters for management console tabs."""

from __future__ import annotations

import tkinter as tk
from collections import Counter

from systems import SYSTEMS
from warehouse import location_name


def paint_overview(c, w, h, state, learning=None, core=None):
    s = state
    profile = SYSTEMS[s.system_key]
    bins = sum(len(stack) for stack in s.stacks)
    cap = 16 * profile.stack_height
    cards = [
        ("System", profile.name),
        ("Architektur", profile.architecture),
        ("Bestand", f"{bins}/{cap} Bins"),
        ("Aufträge fertig", str(s.completed)),
        ("Fehler", str(s.missed)),
        ("Punkte", str(s.score)),
        ("Mensch-Tasks", str(s.human_tasks)),
        ("Robotik-Tasks", str(s.robot_tasks)),
        ("KI-Zuweisungen", str(s.ai_assignments)),
        ("Autonomie", f"{s.policy.autonomy}%"),
        ("Bots", str(len(s.bots))),
        ("Ports", str(profile.ports)),
    ]
    if learning is not None:
        cards.append(("Lernphase", getattr(learning, "phase_label", lambda: "—")()))
        cards.append(("Lern-Events", str(len(learning.events))))
    cols = 3
    cw, ch = (w - 40) // cols, 70
    for i, (k, v) in enumerate(cards):
        x = 16 + (i % cols) * cw
        y = 16 + (i // cols) * (ch + 10)
        c.create_rectangle(x, y, x + cw - 10, y + ch, fill="#142536", outline="#35e0c1")
        c.create_text(x + 12, y + 16, text=k, anchor="w", fill="#8aa0b3",
                      font=("TkDefaultFont", 9))
        c.create_text(x + 12, y + 42, text=v, anchor="w", fill="#edf5f7",
                      font=("TkDefaultFont", 14, "bold"))

def paint_heatmap(c, w, h, state, learning=None, core=None):
    s = state
    profile = SYSTEMS[s.system_key]
    margin = 40
    cell = min((w - 2 * margin) / 4, (h - 2 * margin - 30) / 4)
    max_bins = max(1, max(len(stack) for stack in s.stacks))
    c.create_text(16, 14, text="Bestands-Heatmap ( pro Slot )", anchor="w",
                  fill="#35e0c1", font=("TkDefaultFont", 11, "bold"))
    for idx in range(16):
        col, row = idx % 4, idx // 4
        x0 = margin + col * cell
        y0 = margin + 20 + row * cell
        n = len(s.stacks[idx])
        intensity = int(40 + 180 * (n / max_bins))
        color = f"#{intensity:02x}{90:02x}{70:02x}" if n else "#1a2d44"
        c.create_rectangle(x0, y0, x0 + cell - 4, y0 + cell - 4,
                           fill=color, outline="#3a5670")
        label = location_name(idx, s.system_key)
        c.create_text(x0 + cell / 2, y0 + cell / 2 - 6, text=label,
                      fill="#edf5f7", font=("TkDefaultFont", 8, "bold"))
        c.create_text(x0 + cell / 2, y0 + cell / 2 + 10, text=f"{n} Bins",
                      fill="#c5d4e4", font=("TkDefaultFont", 8))
    c.create_text(16, h - 18, text=f"Stack-Höhe max. {profile.stack_height}",
                  anchor="w", fill="#8aa0b3", font=("TkDefaultFont", 8))

def paint_throughput(c, w, h, state, learning=None, core=None):
    s = state
    c.create_text(16, 14, text="Durchsatz & Last", anchor="w",
                  fill="#35e0c1", font=("TkDefaultFont", 11, "bold"))
    metrics = [
        ("Fertig", s.completed, "#35e0c1"),
        ("Fehler", s.missed, "#e74c3c"),
        ("Mensch", s.human_tasks, "#ffc857"),
        ("Robotik", s.robot_tasks, "#5dade2"),
        ("KI-Zuweis.", s.ai_assignments, "#a569bd"),
        ("Verkehr", s.traffic_jams, "#e67e22"),
    ]
    max_v = max(1, max(v for _, v, _ in metrics))
    bar_h = 28
    top = 50
    for i, (label, val, color) in enumerate(metrics):
        y = top + i * (bar_h + 14)
        c.create_text(16, y + bar_h / 2, text=label, anchor="w", fill="#c5d4e4",
                      font=("TkDefaultFont", 9))
        x0 = 110
        full = w - 160
        bw = int(full * val / max_v)
        c.create_rectangle(x0, y, x0 + full, y + bar_h, fill="#1a2d44", outline="")
        c.create_rectangle(x0, y, x0 + max(2, bw), y + bar_h, fill=color, outline="")
        c.create_text(x0 + full + 8, y + bar_h / 2, text=str(val), anchor="w",
                      fill="#edf5f7", font=("TkDefaultFont", 10, "bold"))

