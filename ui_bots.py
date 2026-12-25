import tkinter as tk

from models import GameState


def build_bot_panel(parent, charge_callback):
    parent.grid_rowconfigure(0, weight=1)
    parent.grid_columnconfigure(2, weight=1)
    panel = tk.Frame(parent, bg="#111e31", padx=12, pady=12)
    panel.grid(row=0, column=2, sticky="nsew", padx=6)
    tk.Label(panel, text="ROBOTERFLOTTE", fg="#35e0c1", bg="#111e31",
             font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 10))
    bot_frame = tk.Frame(panel, bg="#111e31")
    bot_frame.pack(fill="x")
    port = tk.Label(panel, text="", fg="#aab9ca", bg="#111e31")
    port.pack(anchor="w", pady=(8, 0))
    tk.Label(panel, text="LAGERMITARBEITER", fg="#35e0c1", bg="#111e31").pack(anchor="w", pady=(14, 6))
    worker = tk.Label(panel, text="", justify="left", bg="#172840", fg="white", padx=8, pady=8)
    worker.pack(fill="x")
    metrics = tk.Label(panel, text="", justify="left", bg="#111e31", fg="#aab9ca")
    metrics.pack(anchor="w", pady=12)
    charge = tk.Button(panel, text="MANUELL ZUM LADEN SCHICKEN", command=charge_callback)
    charge.pack(fill="x")
    return panel, bot_frame, [], port, worker, metrics, charge


def refresh_bots(frame, labels, state: GameState):
    if len(labels) != len(state.bots):
        for label in labels:
            label.destroy()
        labels = []
        for _ in state.bots:
            label = tk.Label(
                frame, text="", justify="left", anchor="w",
                bg="#172840", fg="white", padx=8, pady=8,
            )
            label.pack(fill="x", pady=3)
            labels.append(label)
    for label, bot in zip(labels, state.bots):
        status = ("Störung" if bot.failure_remaining else "Lädt" if bot.charging
                  else "Ladefreigabe wartet" if bot.charge_requested
                  else "Wartet auf Ladegerät" if bot.charge_approved
                  else "Auftrag läuft" if bot.busy else "Bereit")
        route = f" · {bot.route_lane}" if bot.route_lane else ""
        label.configure(text=f"{bot.bot_id} · {status}{route}\nAkku {bot.battery}% · Energie {round(bot.energy)}")
    return labels
