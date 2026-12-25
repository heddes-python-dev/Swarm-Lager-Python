"""WMS tabs: bookings form + movement history."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from wms_service import WmsService


def build_move_tab(parent: tk.Frame, service: WmsService, user_id, on_refresh) -> tk.Label:
    form = tk.LabelFrame(
        parent, text="Bestandsbuchung",
        fg="#35e0c1", bg="#111e31", padx=10, pady=10,
    )
    form.pack(fill="x", padx=8, pady=8)
    kind = tk.StringVar(value="RECEIVE")
    sku = tk.StringVar()
    qty = tk.StringVar(value="1")
    frm = tk.StringVar()
    to = tk.StringVar(value="WE-01")
    ref = tk.StringVar()

    row1 = tk.Frame(form, bg="#111e31")
    row1.pack(fill="x", pady=4)
    tk.Label(row1, text="Art", fg="#aab9ca", bg="#111e31").pack(side="left")
    ttk.Combobox(
        row1, textvariable=kind, width=12, state="readonly",
        values=["RECEIVE", "ISSUE", "TRANSFER", "ADJUST"],
    ).pack(side="left", padx=6)
    tk.Label(row1, text="SKU", fg="#aab9ca", bg="#111e31").pack(side="left", padx=(12, 0))
    tk.Entry(row1, textvariable=sku, width=12).pack(side="left", padx=6)
    tk.Label(row1, text="Menge", fg="#aab9ca", bg="#111e31").pack(side="left")
    tk.Entry(row1, textvariable=qty, width=8).pack(side="left", padx=6)

    row2 = tk.Frame(form, bg="#111e31")
    row2.pack(fill="x", pady=4)
    tk.Label(row2, text="Von Ort", fg="#aab9ca", bg="#111e31").pack(side="left")
    tk.Entry(row2, textvariable=frm, width=12).pack(side="left", padx=6)
    tk.Label(row2, text="Nach Ort", fg="#aab9ca", bg="#111e31").pack(side="left")
    tk.Entry(row2, textvariable=to, width=12).pack(side="left", padx=6)
    tk.Label(row2, text="Referenz", fg="#aab9ca", bg="#111e31").pack(side="left")
    tk.Entry(row2, textvariable=ref, width=16).pack(side="left", padx=6)

    msg = tk.Label(form, text="", fg="#35e0c1", bg="#111e31", justify="left")

    def book():
        try:
            k = kind.get()
            s = sku.get().strip().upper()
            q = int(qty.get())
            f = frm.get().strip().upper() or None
            t = to.get().strip().upper() or None
            r = ref.get().strip()
            if k == "RECEIVE":
                if not t:
                    raise ValueError("Nach Ort ist Pflicht.")
                text = service.receive(s, q, t, r, user_id)
            elif k == "ISSUE":
                if not f:
                    raise ValueError("Von Ort ist Pflicht.")
                text = service.issue(s, q, f, r, user_id)
            elif k == "TRANSFER":
                if not f or not t:
                    raise ValueError("Von und Nach Ort sind Pflicht.")
                text = service.transfer(s, q, f, t, r, user_id)
            elif k == "ADJUST":
                if not t:
                    raise ValueError("Ort (Nach Ort) ist Pflicht.")
                text = service.adjust(s, t, q, r, user_id)
            else:
                raise ValueError("Unbekannte Buchungsart")
            msg.configure(text=text)
            on_refresh()
        except Exception as exc:
            messagebox.showerror("Buchung", str(exc), parent=parent)

    tk.Button(form, text="BUCHEN", command=book).pack(anchor="w", pady=8)
    msg.pack(anchor="w")
    tk.Label(
        parent,
        text="RECEIVE: Eingang · ISSUE: Ausgang · TRANSFER: Umlagerung · "
             "ADJUST: neuer Absolutbestand am Nach-Ort",
        fg="#8aa0b3", bg="#0b1526", justify="left",
    ).pack(anchor="w", padx=12, pady=8)
    return msg


def build_history_tab(parent: tk.Frame) -> ttk.Treeview:
    cols = ("id", "time", "kind", "sku", "qty", "from", "to", "ref", "detail")
    tree = ttk.Treeview(parent, columns=cols, show="headings", height=20)
    for c, t, w in (
        ("id", "ID", 50), ("time", "Zeit", 130), ("kind", "Art", 80),
        ("sku", "SKU", 80), ("qty", "Menge", 60), ("from", "Von", 70),
        ("to", "Nach", 70), ("ref", "Ref", 80), ("detail", "Detail", 180),
    ):
        tree.heading(c, text=t)
        tree.column(c, width=w)
    tree.pack(fill="both", expand=True, padx=8, pady=8)
    return tree


def fill_history(tree: ttk.Treeview, service: WmsService) -> None:
    for i in tree.get_children():
        tree.delete(i)
    for m in service.store.list_movements(80):
        tree.insert(
            "", "end",
            values=(
                m.movement_id, m.created_at, m.kind, m.sku, m.qty,
                m.from_location or "", m.to_location or "",
                m.reference, m.detail,
            ),
        )
