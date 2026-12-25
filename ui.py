import tkinter as tk
from tkinter import ttk

from models import GameState
from policy import AI_FEATURE_LABELS, HUMAN_ROLE_LABELS, ROBOT_ROLE_LABELS, autonomy_mode
from systems import PROFILE_NOTE, SYSTEMS
from ui_bots import build_bot_panel, refresh_bots
from ui_queue import refresh_queue
from ui_warehouse_3d import Warehouse3D


class GameUI:
    def __init__(self, root, start, delivery, rebalance, choose_task, choose_system,
                 configure_policy, charge_bots, show_activity, show_fleet, show_metrics,
                 show_status, show_management=None, start_auto=None):
        self.root = root
        self.start = start
        self.start_auto = start_auto or start
        self.delivery = delivery
        self.rebalance = rebalance
        self.choose_task = choose_task
        self.choose_system = choose_system
        self.configure_policy = configure_policy
        self.charge_bots = charge_bots
        self.show_activity = show_activity
        self.show_fleet = show_fleet
        self.show_metrics = show_metrics
        self.show_status = show_status
        self.show_management = show_management or (lambda: None)
        self.root.title("Swarm Lager – Python Edition")
        self.root.geometry("1280x800")
        self.root.minsize(1000, 680)
        self.root.configure(bg="#0b1526")
        self._build_header()
        self._build_body()
        self._build_footer()

    def _build_header(self):
        bar = tk.Frame(self.root, bg="#111e31", padx=18, pady=14)
        bar.pack(fill="x", padx=12, pady=(12, 6))
        tk.Label(bar, text="SWARM LAGER", fg="#35e0c1", bg="#111e31",
                 font=("Segoe UI", 24, "bold")).pack(side="left")
        self.timer = tk.Label(bar, text="03:00", fg="white", bg="#111e31", font=("Segoe UI", 16, "bold"))
        self.timer.pack(side="left", padx=28)
        self.score = tk.Label(bar, text="Punkte 0", fg="white", bg="#111e31", font=("Segoe UI", 13))
        self.score.pack(side="left")
        self.start_button = tk.Button(bar, text="SCHICHT STARTEN", command=self.start)
        self.start_button.pack(side="right")
        self.auto_button = tk.Button(
            bar, text="VOLLAUTOMATIK", command=self.start_auto,
            bg="#1a4a40", fg="#35e0c1", activebackground="#226b5c",
        )
        self.auto_button.pack(side="right", padx=4)
        self.system_var = tk.StringVar(value=SYSTEMS["autostore"].name)
        self.system_box = ttk.Combobox(
            bar, textvariable=self.system_var, state="readonly",
            values=[profile.name for profile in SYSTEMS.values()], width=24,
        )
        self.system_box.pack(side="right", padx=10)
        self.system_box.bind("<<ComboboxSelected>>", self._system_changed)
        self.settings_button = tk.Button(bar, text="ROLLEN & KI", command=self.configure_policy)
        self.settings_button.pack(side="right", padx=8)
        for title, callback in (
            ("SYSTEM", self.show_management),
            ("SOLL / IST", self.show_status),
            ("KENNZAHLEN", self.show_metrics),
            ("FLOTTE", self.show_fleet),
            ("ABLAUF", self.show_activity),
        ):
            tk.Button(bar, text=title, command=callback).pack(side="right", padx=3)
        self.system_info = tk.Label(
            self.root, text="", anchor="w", wraplength=1200,
            bg="#111e31", fg="#aab9ca", padx=14, pady=8,
        )
        self.system_info.pack(fill="x", padx=12, pady=(0, 4))
        self.policy_info = tk.Label(self.root, text="", anchor="w", bg="#111e31", fg="#35e0c1", padx=14, pady=6)
        self.policy_info.pack(fill="x", padx=12, pady=(0, 4))

    def _build_body(self):
        body = tk.Frame(self.root, bg="#0b1526")
        body.pack(fill="both", expand=True, padx=12, pady=6)
        left = self._panel(body, "WARTEZONE", 0, 0, 1)
        self.queue_frame = tk.Frame(left, bg="#111e31")
        self.queue_frame.pack(fill="both", expand=True)
        self.delivery_button = tk.Button(left, text="WARENEINGANG MELDEN", command=self.delivery)
        self.delivery_button.pack(fill="x", pady=(8, 0))
        self._build_warehouse(body)
        (_, self.bot_frame, self.bot_labels, self.port_label, self.human_label,
         self.metrics, self.charge_button) = build_bot_panel(body, self.charge_bots)

    def _panel(self, parent, title, row, column, weight):
        parent.grid_rowconfigure(row, weight=1)
        parent.grid_columnconfigure(column, weight=weight)
        frame = tk.Frame(parent, bg="#111e31", padx=12, pady=12)
        frame.grid(row=row, column=column, sticky="nsew", padx=6)
        tk.Label(frame, text=title, fg="#35e0c1", bg="#111e31",
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 10))
        return frame

    def _build_warehouse(self, parent):
        self.warehouse_view = Warehouse3D(parent, self.rebalance)
        self.sort_button = self.warehouse_view.sort_button

    def _build_footer(self):
        self.event = tk.Label(self.root, text="", anchor="w", bg="#111e31", fg="#aab9ca", padx=14, pady=10)
        self.event.pack(fill="x", padx=12, pady=(6, 12))

    def refresh(self, state: GameState, choose_task):
        profile = SYSTEMS[state.system_key]
        human_count = sum(state.policy.human_roles.values())
        robot_count = sum(state.policy.robot_roles.values())
        self.system_var.set(profile.name)
        self.system_box.configure(state="disabled" if state.running else "readonly")
        self.system_info.configure(text=f"{profile.description}  {PROFILE_NOTE}")
        self.policy_info.configure(
            text=f"Mensch: {human_count}/{len(HUMAN_ROLE_LABELS)} Rollen · "
            f"Robotik: {robot_count}/{len(ROBOT_ROLE_LABELS)} Fähigkeiten · "
            f"KI: {autonomy_mode(state)} ({state.policy.autonomy}%) · "
            f"Funktionen: {sum(state.policy.ai_features.values())}/{len(AI_FEATURE_LABELS)} · "
            f"Schicht: {state.policy.shift_minutes} Min. · Aufträge alle {state.policy.order_interval} s · "
            f"Seed {state.policy.seed}"
        )
        self.settings_button.configure(state="disabled" if state.running else "normal")
        self.timer.configure(text=f"{state.seconds // 60:02d}:{state.seconds % 60:02d}")
        self.score.configure(text=f"Punkte {state.score}")
        if hasattr(self, "learning") and hasattr(self.warehouse_view, "set_learning"):
            self.warehouse_view.set_learning(self.learning)
        self.warehouse_view.refresh(state)
        refresh_queue(self.queue_frame, state, choose_task)
        self.bot_labels = refresh_bots(self.bot_frame, self.bot_labels, state)
        self.human_label.configure(text=f"Status: {'ARBEITET' if state.human_busy else 'BEREIT'}\n"
                                   f"Qualität: {state.quality}%\nBelastung: {state.fatigue}%")
        self.port_label.configure(text=f"Bedienports: {profile.ports} · aktive Mitarbeiter: 1")
        err_hint = ""
        if state.error_log:
            last = state.error_log[-1]
            err_hint = f"\nLetzter Fehler: {last.get('detail', last.get('kind', ''))[:70]}"
        queue_full = sum(1 for e in state.error_log if e.get("kind") == "QUEUE_FULL")
        self.metrics.configure(
            text=(
                f"Aufträge: {state.completed} · Fehler: {state.missed}"
                f" (davon Warteschlange voll: {queue_full})\n"
                f"Mensch: {state.human_tasks} · Robotik: {state.robot_tasks} · "
                f"KI-Zuweisungen: {state.ai_assignments}\n"
                f"Verkehrswarten: {state.traffic_jams} · Konflikte vermieden: "
                f"{state.deadlocks_avoided}"
                f"{err_hint}"
            )
        )
        self.event.configure(text=state.last_event)
        self.delivery_button.configure(state="normal" if state.running and not state.active_workflow else "disabled")
        can_relocate = state.policy.robot_roles["RELOCATION"] and state.policy.robot_roles["TRANSPORT"]
        self.sort_button.configure(
            state="normal" if state.running and can_relocate and not state.active_workflow else "disabled"
        )
        needs_charge = any(
            bot.battery <= 35 and not bot.busy and not bot.charging
            and not bot.charge_approved and not bot.failure_remaining
            for bot in state.bots
        )
        lowest = min((bot.battery for bot in state.bots), default=100)
        self.charge_button.configure(
            state="normal" if state.running and needs_charge else "disabled",
            text=(
                f"MANUELL ZUM LADEN SCHICKEN (≤35 %, min {lowest}%)"
                if state.running else "MANUELL ZUM LADEN SCHICKEN"
            ),
        )
        self.start_button.configure(
            text="SCHICHT LÄUFT" if state.running else "SCHICHT STARTEN",
            state="disabled" if state.running else "normal",
        )
        if hasattr(self, "auto_button"):
            self.auto_button.configure(
                state="disabled" if state.running else "normal",
                text="AUTOMATIK LÄUFT" if state.running else "VOLLAUTOMATIK",
            )

    def _system_changed(self, _):
        self.choose_system(self.system_var.get())
