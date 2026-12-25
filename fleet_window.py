import tkinter as tk
from tkinter import ttk


class FleetWindow(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Flotte, Laden und Verkehrsreservierungen")
        self.geometry("950x500")
        self.status = ttk.Label(self, text="Noch keine Schicht gestartet.")
        self.status.pack(anchor="w", padx=10, pady=8)
        self.bot_snapshot = None
        self.route_snapshot = None
        self.bots = ttk.Treeview(
            self, columns=("bot", "status", "battery", "location", "route", "repair"),
            show="headings", height=6,
        )
        for name, title, width in (
            ("bot", "Bot", 90), ("status", "Zustand", 150), ("battery", "Akku", 120),
            ("location", "Standort", 100), ("route", "Route / Ziel", 250),
            ("repair", "Ausfall / Reparatur", 130),
        ):
            self.bots.heading(name, text=title)
            self.bots.column(name, width=width, anchor="w")
        self.bots.pack(fill="x", padx=10)
        self.routes = ttk.Treeview(
            self, columns=("resource", "start", "end", "bot"), show="headings",
        )
        for name, title, width in (
            ("resource", "Reservierte Kante / Knoten", 340),
            ("start", "Von (s)", 120), ("end", "Bis (s)", 120), ("bot", "Bot", 120),
        ):
            self.routes.heading(name, text=title)
            self.routes.column(name, width=width, anchor="w")
        self.routes.pack(fill="both", expand=True, padx=10, pady=10)

    def refresh(self, state, core):
        if core is None:
            return
        battery = core.model["battery"]
        queued = sum(bot.charge_approved for bot in state.bots)
        self.status.configure(
            text=f"Ladestationen: {battery['chargers']} · Ladeaufträge: {queued} · "
            f"aktive Reservierungen: {sum(r['end_s'] > core.sim_time_s for r in core.fleet.table.reservations)}"
        )
        bot_rows = []
        for bot in state.bots:
            status = ("Ausfall" if bot.failure_remaining else "Lädt" if bot.charging
                      else "Wartet auf Ladegerät" if bot.charge_approved
                      else "Ladefreigabe" if bot.charge_requested
                      else "Fährt" if bot.busy else "Bereit")
            location = "Port" if bot.location_slot is None else f"Platz {bot.location_slot}"
            target = "—" if bot.destination_slot is None else f"Platz {bot.destination_slot}"
            bot_rows.append((
                bot.bot_id, status, f"{bot.battery}% ({bot.battery_wh:.1f} Wh)",
                location, f"{bot.route_lane or '—'} → {target}", f"{bot.failure_remaining}s",
            ))
        if bot_rows != self.bot_snapshot:
            self.bots.delete(*self.bots.get_children())
            for row in bot_rows:
                self.bots.insert("", "end", values=row)
            self.bot_snapshot = bot_rows
        route_rows = [
            (item["resource"], f"{item['start_s']:.2f}", f"{item['end_s']:.2f}", item["bot_id"])
            for item in core.fleet.table.reservations if item["end_s"] > core.sim_time_s
        ]
        if route_rows != self.route_snapshot:
            self.routes.delete(*self.routes.get_children())
            for row in route_rows:
                self.routes.insert("", "end", values=row)
            self.route_snapshot = route_rows
