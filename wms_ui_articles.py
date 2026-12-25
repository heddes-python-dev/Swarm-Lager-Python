"""WMS tab: article master data."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from wms_models import Article
from wms_service import WmsService


def build_articles_tab(parent: tk.Frame, service: WmsService, on_refresh) -> tuple:
    form = tk.LabelFrame(
        parent, text="Artikel anlegen / ändern",
        fg="#35e0c1", bg="#111e31", padx=8, pady=8,
    )
    form.pack(fill="x", padx=8, pady=6)
    vars_ = {
        "sku": tk.StringVar(), "name": tk.StringVar(), "unit": tk.StringVar(value="Stk"),
        "weight_g": tk.StringVar(value="0"), "length_mm": tk.StringVar(value="0"),
        "width_mm": tk.StringVar(value="0"), "height_mm": tk.StringVar(value="0"),
        "tote_type": tk.StringVar(value="standard"), "min_stock": tk.StringVar(value="0"),
        "color": tk.StringVar(value="#35e0c1"), "note": tk.StringVar(),
    }
    fields = [
        ("SKU", "sku"), ("Name", "name"), ("Einheit", "unit"),
        ("Gewicht g", "weight_g"), ("L mm", "length_mm"), ("B mm", "width_mm"),
        ("H mm", "height_mm"), ("Behälter", "tote_type"), ("Min-Bestand", "min_stock"),
        ("Farbe", "color"), ("Notiz", "note"),
    ]
    for i, (label, key) in enumerate(fields):
        r, c = divmod(i, 4)
        cell = tk.Frame(form, bg="#111e31")
        cell.grid(row=r, column=c, sticky="ew", padx=4, pady=3)
        tk.Label(cell, text=label, fg="#aab9ca", bg="#111e31").pack(anchor="w")
        tk.Entry(cell, textvariable=vars_[key], width=16).pack(fill="x")

    def save():
        try:
            a = Article(
                sku=vars_["sku"].get(), name=vars_["name"].get(),
                unit=vars_["unit"].get() or "Stk",
                weight_g=int(vars_["weight_g"].get() or 0),
                length_mm=int(vars_["length_mm"].get() or 0),
                width_mm=int(vars_["width_mm"].get() or 0),
                height_mm=int(vars_["height_mm"].get() or 0),
                tote_type=vars_["tote_type"].get() or "standard",
                min_stock=int(vars_["min_stock"].get() or 0),
                color=vars_["color"].get() or "#35e0c1",
                note=vars_["note"].get(),
            )
            service.save_article(a)
            on_refresh()
            messagebox.showinfo("Artikel", f"{a.sku} gespeichert.", parent=parent)
        except Exception as exc:
            messagebox.showerror("Artikel", str(exc), parent=parent)

    def deactivate():
        sku = vars_["sku"].get().strip().upper()
        if sku:
            service.store.deactivate_article(sku)
            on_refresh()

    btns = tk.Frame(form, bg="#111e31")
    btns.grid(row=3, column=0, columnspan=4, sticky="w", pady=6)
    tk.Button(btns, text="Speichern", command=save).pack(side="left", padx=2)
    tk.Button(btns, text="Deaktivieren", command=deactivate).pack(side="left", padx=2)

    cols = ("sku", "name", "unit", "weight", "min", "tote", "active")
    tree = ttk.Treeview(parent, columns=cols, show="headings", height=12)
    for c, t, w in (
        ("sku", "SKU", 90), ("name", "Name", 180), ("unit", "ME", 50),
        ("weight", "g", 60), ("min", "Min", 50), ("tote", "Behälter", 80),
        ("active", "Aktiv", 50),
    ):
        tree.heading(c, text=t)
        tree.column(c, width=w)
    tree.pack(fill="both", expand=True, padx=8, pady=4)

    def load_sel(_=None):
        sel = tree.selection()
        if not sel:
            return
        sku = tree.item(sel[0], "values")[0]
        a = service.store.get_article(sku)
        if not a:
            return
        vars_["sku"].set(a.sku)
        vars_["name"].set(a.name)
        vars_["unit"].set(a.unit)
        vars_["weight_g"].set(str(a.weight_g))
        vars_["length_mm"].set(str(a.length_mm))
        vars_["width_mm"].set(str(a.width_mm))
        vars_["height_mm"].set(str(a.height_mm))
        vars_["tote_type"].set(a.tote_type)
        vars_["min_stock"].set(str(a.min_stock))
        vars_["color"].set(a.color)
        vars_["note"].set(a.note)

    tree.bind("<<TreeviewSelect>>", load_sel)
    return tree, vars_


def fill_articles(tree: ttk.Treeview, service: WmsService) -> None:
    for i in tree.get_children():
        tree.delete(i)
    for a in service.store.list_articles():
        tree.insert(
            "", "end",
            values=(a.sku, a.name, a.unit, a.weight_g, a.min_stock, a.tote_type,
                    "ja" if a.active else "nein"),
        )
