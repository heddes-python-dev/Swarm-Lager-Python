"""Canvas painters for energy, traffic, funnel, twin, errors."""

from __future__ import annotations

import tkinter as tk
from collections import Counter

def paint_energy(c, w, h, state, learning=None, core=None):
    s = state
    c.create_text(16, 14, text="Energie & Ladezustand der Flotte", anchor="w",
                  fill="#35e0c1", font=("TkDefaultFont", 11, "bold"))
    n = max(1, len(s.bots))
    slot_w = (w - 40) / n
    for i, bot in enumerate(s.bots):
        x = 20 + i * slot_w
        c.create_text(x + slot_w / 2, 48, text=bot.bot_id, fill="#c5d4e4",
                      font=("TkDefaultFont", 10, "bold"))
        # Battery vertical bar
        bx, by, bw, bh = x + slot_w / 2 - 28, 70, 56, h - 140
        c.create_rectangle(bx, by, bx + bw, by + bh, fill="#1a2d44", outline="#3a5670")
        fill_h = int(bh * max(0, min(100, bot.battery)) / 100)
        color = "#35e0c1" if bot.battery > 40 else "#ffc857" if bot.battery > 20 else "#e74c3c"
        c.create_rectangle(bx, by + bh - fill_h, bx + bw, by + bh, fill=color, outline="")
        c.create_text(x + slot_w / 2, by + bh + 16, text=f"{bot.battery}%",
                      fill="#edf5f7", font=("TkDefaultFont", 11, "bold"))
        status = ("LÄDT" if bot.charging else "STÖRUNG" if bot.failure_remaining
                  else "ARBEIT" if bot.busy else "BEREIT")
        c.create_text(x + slot_w / 2, by + bh + 36, text=status,
                      fill="#8aa0b3", font=("TkDefaultFont", 8))
        c.create_text(x + slot_w / 2, by + bh + 52, text=f"E={round(bot.energy)}",
                      fill="#6b8298", font=("TkDefaultFont", 8))

def paint_traffic(c, w, h, state, learning=None, core=None):
    s = state
    c.create_text(16, 14, text="Verkehr · Reservierungen · Routen", anchor="w",
                  fill="#35e0c1", font=("TkDefaultFont", 11, "bold"))
    # Simple lane schematic
    c.create_rectangle(40, 60, w - 40, h - 40, fill="#0f1c2e", outline="#3a5670")
    for i in range(1, 4):
        y = 60 + i * (h - 100) / 4
        c.create_line(40, y, w - 40, y, fill="#24384c", dash=(4, 4))
    c.create_text(w / 2, h - 20, text=f"Verkehrswarten: {s.traffic_jams}  ·  "
                  f"Konflikte vermieden: {s.deadlocks_avoided}",
                  fill="#aab9ca", font=("TkDefaultFont", 9))
    for i, bot in enumerate(s.bots):
        y = 80 + i * 50
        x = 80 + (i * 90) % max(1, int(w - 200))
        color = "#e74c3c" if bot.failure_remaining else "#35e0c1"
        c.create_oval(x - 14, y - 14, x + 14, y + 14, fill=color, outline="#edf5f7")
        c.create_text(x, y + 28, text=f"{bot.bot_id}", fill="#c5d4e4",
                      font=("TkDefaultFont", 8))
        route = bot.route_lane or "—"
        c.create_text(x + 40, y, text=route, anchor="w", fill="#8aa0b3",
                      font=("TkDefaultFont", 8))
        if bot.busy and bot.route_lane:
            c.create_line(x + 14, y, min(w - 60, x + 120), y, fill="#5dade2", arrow=tk.LAST)

def paint_funnel(c, w, h, state, learning=None, core=None):
    s = state
    c.create_text(16, 14, text="Auftrags-Trichter", anchor="w",
                  fill="#35e0c1", font=("TkDefaultFont", 11, "bold"))
    queue_n = len(s.queue)
    stages = [
        ("In Queue", queue_n, "#5dade2"),
        ("In Arbeit (Bots busy)", sum(1 for b in s.bots if b.busy), "#ffc857"),
        ("Fertig", s.completed, "#35e0c1"),
        ("Fehler / verworfen", s.missed, "#e74c3c"),
    ]
    max_v = max(1, max(v for _, v, _ in stages))
    cy = h / 2
    for i, (label, val, color) in enumerate(stages):
        width_frac = 0.25 + 0.55 * (val / max_v)
        bw = (w - 80) * width_frac
        x0 = (w - bw) / 2
        y = 50 + i * 70
        c.create_polygon(
            x0, y, x0 + bw, y, x0 + bw * 0.92, y + 48, x0 + bw * 0.08, y + 48,
            fill=color, outline="#0b1526",
        )
        c.create_text(w / 2, y + 24, text=f"{label}: {val}",
                      fill="#0b1526", font=("TkDefaultFont", 11, "bold"))

def paint_twin(c, w, h, state, learning=None, core=None):
    c.create_text(16, 14, text="Digital Twin / Hardware-in-the-Loop", anchor="w",
                  fill="#35e0c1", font=("TkDefaultFont", 11, "bold"))
    # Three columns: Sim | Bridge | Model
    cols = [
        ("SIMULATION\n(Wahrheit)", "#35e0c1",
         "sim_core\nDispatcher\nFleet\nMetrics\nLearning"),
        ("ADAPTER\n(Brücke)", "#ffc857",
         "MOVE_TO\nLIFT_BIN\nDROP_BIN\nACK / POS\nWatchdog"),
        ("PHYSISCHES MODELL\n(Actuator)", "#5dade2",
         "4×4 / 5×5 Tisch\n1–2 Bots\nPort + LED\nRFID optional\nNot-Aus"),
    ]
    cw = (w - 60) / 3
    for i, (title, color, body) in enumerate(cols):
        x = 20 + i * cw
        c.create_rectangle(x, 50, x + cw - 16, h - 50, fill="#142536", outline=color, width=2)
        c.create_text(x + (cw - 16) / 2, 80, text=title, fill=color,
                      font=("TkDefaultFont", 10, "bold"), justify="center")
        c.create_text(x + (cw - 16) / 2, 180, text=body, fill="#c5d4e4",
                      font=("TkDefaultFont", 9), justify="center")
        if i < 2:
            c.create_line(x + cw - 16, h / 2, x + cw, h / 2, fill="#8aa0b3", arrow=tk.LAST)
    hw = None
    if core is not None:
        hw = getattr(core, "hardware", None)
    status = "Mock-Adapter aktiv" if hw else "Kein Hardware-Adapter (Sim-Only)"
    c.create_text(w / 2, h - 24, text=status, fill="#aab9ca",
                  font=("TkDefaultFont", 9))

def paint_errors(c, w, h, state, learning=None, core=None):
    c.create_text(16, 14, text="Fehler-Timeline", anchor="w",
                  fill="#35e0c1", font=("TkDefaultFont", 11, "bold"))
    log = list(getattr(state, "error_log", []) or [])
    learn_events = list(getattr(learning, "events", []) or []) if learning else []
    if not log and not learn_events:
        c.create_text(w / 2, h / 2, text="Noch keine Fehler protokolliert.",
                      fill="#8aa0b3", font=("TkDefaultFont", 11))
        return
    # Kind histogram
    kinds = Counter(e.get("kind", "?") for e in log)
    for e in learn_events:
        kinds[getattr(e, "kind", "?")] += 1
    top = 40
    c.create_text(16, top, text="Häufigkeit nach Art", anchor="w", fill="#aab9ca")
    max_c = max(1, max(kinds.values()))
    for i, (kind, n) in enumerate(kinds.most_common(8)):
        y = top + 24 + i * 22
        c.create_text(16, y, text=kind, anchor="w", fill="#c5d4e4",
                      font=("TkDefaultFont", 8))
        bw = int((w / 2 - 140) * n / max_c)
        c.create_rectangle(130, y - 8, 130 + max(2, bw), y + 8, fill="#e74c3c", outline="")
        c.create_text(130 + max(2, bw) + 6, y, text=str(n), anchor="w", fill="#edf5f7")
    # Last details
    c.create_text(w / 2 + 10, top, text="Letzte Einträge", anchor="w", fill="#aab9ca")
    recent = log[-12:] if log else []
    for i, e in enumerate(reversed(recent)):
        y = top + 24 + i * 22
        if y > h - 20:
            break
        txt = f"t={e.get('time_s', '?')}  {e.get('detail', e.get('kind', ''))[:48]}"
        c.create_text(w / 2 + 10, y, text=txt, anchor="w", fill="#c5d4e4",
                      font=("TkDefaultFont", 8))

