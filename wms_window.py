"""WMS shell window — tabs delegated to small UI modules (≤150 lines each)."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from wms_service import WmsService
from wms_ui_articles import build_articles_tab, fill_articles
from wms_ui_locations import build_locations_tab, fill_locations
from wms_ui_moves import build_history_tab, build_move_tab, fill_history
from wms_ui_stock import build_stock_tab, fill_stock


class WmsWindow(tk.Toplevel):
    """Composition of WMS tabs; no business logic here."""

    def __init__(self, parent, service: WmsService, user_id: str | None = None):
        super().__init__(parent)
        self.title("Lagerverwaltung · Artikel · Orte · Bestand · Bewegungen")
        self.geometry("1000x640")
        self.minsize(860, 520)
        self.configure(bg="#0b1526")
        self.service = service
        self.user_id = user_id

        tk.Label(
            self, text="LAGERVERWALTUNG (WMS)",
            fg="#35e0c1", bg="#0b1526", font=("Segoe UI", 14, "bold"),
        ).pack(anchor="w", padx=12, pady=(12, 4))

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=10, pady=8)
        tab_stock = tk.Frame(nb, bg="#0b1526")
        tab_art = tk.Frame(nb, bg="#0b1526")
        tab_loc = tk.Frame(nb, bg="#0b1526")
        tab_mv = tk.Frame(nb, bg="#0b1526")
        tab_hist = tk.Frame(nb, bg="#0b1526")
        nb.add(tab_stock, text="Bestand")
        nb.add(tab_art, text="Artikel")
        nb.add(tab_loc, text="Lagerorte")
        nb.add(tab_mv, text="Buchungen")
        nb.add(tab_hist, text="Bewegungen")

        self.stock_tree, self.under = build_stock_tab(tab_stock, service, self.refresh)
        self.art_tree, _ = build_articles_tab(tab_art, service, self.refresh)
        self.loc_tree = build_locations_tab(tab_loc, service, self.refresh)
        build_move_tab(tab_mv, service, user_id, self.refresh)
        self.hist_tree = build_history_tab(tab_hist)
        self.refresh()

    def refresh(self) -> None:
        self.service.seed_demo_stock()
        fill_stock(self.stock_tree, self.under, self.service)
        fill_articles(self.art_tree, self.service)
        fill_locations(self.loc_tree, self.service)
        fill_history(self.hist_tree, self.service)
