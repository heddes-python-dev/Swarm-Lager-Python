import tkinter as tk
from tkinter import ttk

from models import GameState
from systems import SYSTEMS
from warehouse_scene import draw_scene


class Warehouse3D:
    """Scrollable + zoomable isometric warehouse panel."""

    def __init__(self, parent, sort_callback):
        parent.grid_rowconfigure(0, weight=1)
        parent.grid_columnconfigure(1, weight=4)
        panel = tk.Frame(parent, bg="#111e31", padx=8, pady=8)
        panel.grid(row=0, column=1, sticky="nsew", padx=4)

        self.title = tk.Label(
            panel, text="", fg="#35e0c1", bg="#111e31",
            font=("Segoe UI", 11, "bold"),
        )
        self.title.pack(anchor="w", pady=(0, 2))

        top_row = tk.Frame(panel, bg="#111e31")
        top_row.pack(fill="x", pady=(0, 4))
        self.capacity = tk.Label(top_row, text="", fg="#aab9ca", bg="#111e31")
        self.capacity.pack(side="left")

        zoom_bar = tk.Frame(top_row, bg="#111e31")
        zoom_bar.pack(side="right")
        tk.Label(zoom_bar, text="Zoom", fg="#8aa0b3", bg="#111e31",
                 font=("Segoe UI", 8)).pack(side="left", padx=(0, 4))
        tk.Button(zoom_bar, text="−", width=2, command=self.zoom_out).pack(side="left", padx=1)
        self.zoom_label = tk.Label(zoom_bar, text="100%", width=5, fg="#edf5f7", bg="#111e31")
        self.zoom_label.pack(side="left")
        tk.Button(zoom_bar, text="+", width=2, command=self.zoom_in).pack(side="left", padx=1)
        tk.Button(zoom_bar, text="100%", width=4, command=self.zoom_reset).pack(side="left", padx=2)

        # Scrollable canvas region
        scroll_host = tk.Frame(panel, bg="#0b1526")
        scroll_host.pack(fill="both", expand=True)
        scroll_host.grid_rowconfigure(0, weight=1)
        scroll_host.grid_columnconfigure(0, weight=1)

        self.canvas = tk.Canvas(
            scroll_host, bg="#0b1526", highlightthickness=0,
            height=380, width=520,
        )
        self.vbar = ttk.Scrollbar(scroll_host, orient="vertical", command=self.canvas.yview)
        self.hbar = ttk.Scrollbar(scroll_host, orient="horizontal", command=self.canvas.xview)
        self.canvas.configure(yscrollcommand=self.vbar.set, xscrollcommand=self.hbar.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.vbar.grid(row=0, column=1, sticky="ns")
        self.hbar.grid(row=1, column=0, sticky="ew")

        self.canvas.bind("<Configure>", self._resize)
        self.canvas.bind("<MouseWheel>", self._on_mousewheel)
        self.canvas.bind("<Button-4>", self._on_mousewheel)
        self.canvas.bind("<Button-5>", self._on_mousewheel)
        self.canvas.bind("<Control-MouseWheel>", self._on_zoom_wheel)
        self.canvas.bind("<Control-Button-4>", self._on_zoom_wheel)
        self.canvas.bind("<Control-Button-5>", self._on_zoom_wheel)
        # Linux drag-scroll
        self.canvas.bind("<ButtonPress-2>", lambda e: self.canvas.scan_mark(e.x, e.y))
        self.canvas.bind("<B2-Motion>", lambda e: self.canvas.scan_dragto(e.x, e.y, gain=1))

        self.sort_button = tk.Button(
            panel, text="HEISSE ARTIKEL SORTIEREN", command=sort_callback,
        )
        self.sort_button.pack(anchor="e", pady=(6, 0))

        self.state = None
        self.learning = None
        self.scene_snapshot = None
        self.scale = 1.0

    def set_learning(self, learning) -> None:
        self.learning = learning

    def zoom_in(self):
        self._set_scale(self.scale + 0.15)

    def zoom_out(self):
        self._set_scale(self.scale - 0.15)

    def zoom_reset(self):
        self._set_scale(1.0)

    def _set_scale(self, value: float):
        self.scale = max(0.5, min(2.5, round(value, 2)))
        self.zoom_label.configure(text=f"{int(self.scale * 100)}%")
        self.scene_snapshot = None  # force redraw
        self._redraw()

    def refresh(self, state: GameState):
        self.state = state
        profile = SYSTEMS[state.system_key]
        self.title.configure(
            text=f"{profile.architecture} · ISOMETRISCHE 3D-ANSICHT",
        )
        capacity = 16 * profile.stack_height
        bins = sum(len(stack) for stack in state.stacks)
        self.capacity.configure(
            text=f"{bins} / {capacity} Bins  ·  Mausrad scrollen  ·  Strg+Mausrad zoomen",
        )
        self.zoom_label.configure(text=f"{int(self.scale * 100)}%")
        snapshot = (
            state.system_key,
            state.policy.human_roles["PICK"],
            state.policy.robot_roles.get("PORT_PICK", False),
            state.policy.autonomy,
            self.scale,
            tuple(tuple((item.sku, item.qty) for item in stack) for stack in state.stacks),
            tuple(
                (
                    bot.bot_id, bool(bot.charging), bot.battery,
                    bool(bot.busy), bot.route_lane, bot.failure_remaining,
                    bot.location_slot, bot.destination_slot,
                )
                for bot in state.bots
            ),
            len(getattr(self.learning, "events", []) or []),
            getattr(self.learning, "phase", None),
            float(getattr(self.learning, "phase_progress", 0) or 0),
        )
        if snapshot != self.scene_snapshot:
            self._redraw()
            self.scene_snapshot = snapshot

    def _redraw(self):
        if self.state is None:
            return
        draw_scene(self.canvas, self.state, self.learning, scale=self.scale)
        bbox = self.canvas.bbox("all")
        if bbox:
            pad = 24
            self.canvas.configure(
                scrollregion=(bbox[0] - pad, bbox[1] - pad, bbox[2] + pad, bbox[3] + pad),
            )

    def _resize(self, _):
        if self.state is not None:
            self._redraw()

    def _on_mousewheel(self, event):
        # Ctrl held → zoom (also bound separately)
        if event.state & 0x4:
            self._on_zoom_wheel(event)
            return
        if getattr(event, "num", None) == 4 or getattr(event, "delta", 0) > 0:
            self.canvas.yview_scroll(-3, "units")
        elif getattr(event, "num", None) == 5 or getattr(event, "delta", 0) < 0:
            self.canvas.yview_scroll(3, "units")

    def _on_zoom_wheel(self, event):
        if getattr(event, "num", None) == 4 or getattr(event, "delta", 0) > 0:
            self.zoom_in()
        else:
            self.zoom_out()
