"""WMS tab: storage locations."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from wms_models import Location
from wms_service import WmsService


def build_locations_tab(parent: tk.Frame, service: WmsService, on_refresh) -> ttk.Treeview:
    form = tk.LabelFrame(
        parent, text="Lagerort anlegen / ändern",
        fg="#35e0c1", bg="#111e31", padx=8, pady=8,
    )
    form.pack(fill="x", padx=8, pady=6)
    vars_ = {
        "location_id": tk.StringVar(), "zone": tk.StringVar(value="LAGER"),
        "aisle": tk.StringVar(), "rack": tk.StringVar(), "level": tk.StringVar(value="1"),
        "capacity_qty": tk.StringVar(value="100"), "capacity_g": tk.StringVar(value="25000"),
        "note": tk.StringVar(),
    }
    fields = [
        ("Ort-ID", "location_id"), ("Zone", "zone"), ("Gang", "aisle"),
        ("Regal", "rack"), ("Ebene", "level"), ("Kap. Stk", "capacity_qty"),
        ("Kap. g", "capacity_g"), ("Notiz", "note"),
    ]
    for i, (label, key) in enumerate(fields):
        r, c = divmod(i, 4)
        cell = tk.Frame(form, bg="#111e31")
        cell.grid(row=r, column=c, sticky="ew", padx=4, pady=3)
        tk.Label(cell, text=label, fg="#aab9ca", bg="#111e31").pack(anchor="w")
        tk.Entry(cell, textvariable=vars_[key], width=14).pack(fill="x")

    def save():
        try:
            loc = Location(
                location_id=vars_["location_id"].get(),
                zone=vars_["zone"].get() or "LAGER",
                aisle=vars_["aisle"].get(), rack=vars_["rack"].get(),
                level=int(vars_["level"].get() or 1),
                capacity_qty=int(vars_["capacity_qty"].get() or 100),
                capacity_g=int(vars_["capacity_g"].get() or 25000),
                note=vars_["note"].get(),
            )
            service.save_location(loc)
            on_refresh()
            messagebox.showinfo("Lagerort", f"{loc.location_id} gespeichert.", parent=parent)
        except Exception as exc:
            messagebox.showerror("Lagerort", str(exc), parent=parent)

    tk.Button(form, text="Speichern", command=save).grid(
        row=2, column=0, sticky="w", pady=6, padx=4,
    )
    cols = ("id", "zone", "aisle", "rack", "level", "cap", "active")
    tree = ttk.Treeview(parent, columns=cols, show="headings", height=12)
    for c, t, w in (
        ("id", "Ort", 90), ("zone", "Zone", 100), ("aisle", "Gang", 60),
        ("rack", "Regal", 60), ("level", "Ebene", 50), ("cap", "Kap. Stk", 70),
        ("active", "Aktiv", 50),
    ):
        tree.heading(c, text=t)
        tree.column(c, width=w)
    tree.pack(fill="both", expand=True, padx=8, pady=4)

    def load_sel(_=None):
        sel = tree.selection()
        if not sel:
            return
        lid = tree.item(sel[0], "values")[0]
        loc = service.store.get_location(lid)
        if not loc:
            return
        vars_["location_id"].set(loc.location_id)
        vars_["zone"].set(loc.zone)
        vars_["aisle"].set(loc.aisle)
        vars_["rack"].set(loc.rack)
        vars_["level"].set(str(loc.level))
        vars_["capacity_qty"].set(str(loc.capacity_qty))
        vars_["capacity_g"].set(str(loc.capacity_g))
        vars_["note"].set(loc.note)

    tree.bind("<<TreeviewSelect>>", load_sel)
    return tree


def fill_locations(tree: ttk.Treeview, service: WmsService) -> None:
    for i in tree.get_children():
        tree.delete(i)
    for loc in service.store.list_locations():
        tree.insert(
            "", "end",
            values=(loc.location_id, loc.zone, loc.aisle, loc.rack, loc.level,
                    loc.capacity_qty, "ja" if loc.active else "nein"),
        )
