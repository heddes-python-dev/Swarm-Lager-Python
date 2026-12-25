"""WMS tab: stock overview."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from wms_service import WmsService


def build_stock_tab(parent: tk.Frame, service: WmsService, on_refresh) -> tuple:
    bar = tk.Frame(parent, bg="#0b1526")
    bar.pack(fill="x", padx=8, pady=6)
    tk.Button(bar, text="Aktualisieren", command=on_refresh).pack(side="left")
    under = tk.Label(bar, text="", fg="#ffc857", bg="#0b1526")
    under.pack(side="left", padx=12)
    cols = ("sku", "name", "location", "qty", "available", "min", "unit")
    tree = ttk.Treeview(parent, columns=cols, show="headings", height=18)
    headers = {
        "sku": "SKU", "name": "Bezeichnung", "location": "Lagerort",
        "qty": "Menge", "available": "Verfügbar", "min": "Min.", "unit": "ME",
    }
    widths = {"sku": 100, "name": 200, "location": 90, "qty": 70,
              "available": 80, "min": 60, "unit": 50}
    for c in cols:
        tree.heading(c, text=headers[c])
        tree.column(c, width=widths[c], anchor="w")
    tree.pack(fill="both", expand=True, padx=8, pady=4)
    tree.tag_configure("low", foreground="#e74c3c")
    return tree, under


def fill_stock(tree: ttk.Treeview, under: tk.Label, service: WmsService) -> None:
    for i in tree.get_children():
        tree.delete(i)
    for row in service.inventory_rows():
        tag = ("low",) if row["below_min"] else ()
        tree.insert(
            "", "end", tags=tag,
            values=(
                row["sku"], row["name"], row["location_id"], row["qty"],
                row["available"], row["min_stock"], row["unit"],
            ),
        )
    low = service.understock()
    if low:
        parts = [f"{s} ({q}/{m})" for s, q, m in low[:6]]
        under.configure(text="Unter Mindestbestand: " + ", ".join(parts))
    else:
        under.configure(text="Keine Unterschreitungen")
