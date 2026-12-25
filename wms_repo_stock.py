"""Stock and movement repository mixin."""

from __future__ import annotations

from wms_models import Movement, StockLine, utc_now


class StockRepoMixin:
    def list_stock(self, sku: str | None = None, location_id: str | None = None) -> list[StockLine]:
        clauses, params = [], []
        if sku:
            clauses.append("sku = ?")
            params.append(sku)
        if location_id:
            clauses.append("location_id = ?")
            params.append(location_id)
        sql = "SELECT * FROM stock"
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY sku, location_id"
        with self.connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [StockLine(r["sku"], r["location_id"], r["qty"], r["reserved"]) for r in rows]

    def stock_qty(self, sku: str, location_id: str | None = None) -> int:
        if location_id:
            with self.connect() as conn:
                r = conn.execute(
                    "SELECT qty FROM stock WHERE sku = ? AND location_id = ?",
                    (sku, location_id),
                ).fetchone()
            return int(r["qty"]) if r else 0
        with self.connect() as conn:
            r = conn.execute(
                "SELECT COALESCE(SUM(qty), 0) AS q FROM stock WHERE sku = ?", (sku,),
            ).fetchone()
        return int(r["q"])

    def set_stock(self, sku: str, location_id: str, qty: int, reserved: int = 0) -> None:
        qty = max(0, int(qty))
        reserved = max(0, int(reserved))
        with self.connect() as conn:
            if qty == 0 and reserved == 0:
                conn.execute(
                    "DELETE FROM stock WHERE sku = ? AND location_id = ?",
                    (sku, location_id),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO stock (sku, location_id, qty, reserved)
                    VALUES (?,?,?,?)
                    ON CONFLICT(sku, location_id) DO UPDATE SET
                        qty=excluded.qty, reserved=excluded.reserved
                    """,
                    (sku, location_id, qty, reserved),
                )

    def add_movement(self, m: Movement) -> int:
        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO movements
                (created_at, kind, sku, qty, from_location, to_location, reference, user_id, detail)
                VALUES (?,?,?,?,?,?,?,?,?)
                """,
                (
                    m.created_at or utc_now(), m.kind, m.sku, m.qty,
                    m.from_location, m.to_location, m.reference, m.user_id, m.detail,
                ),
            )
            return int(cur.lastrowid)

    def list_movements(self, limit: int = 100) -> list[Movement]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM movements ORDER BY id DESC LIMIT ?", (limit,),
            ).fetchall()
        return [
            Movement(
                r["id"], r["created_at"], r["kind"], r["sku"], r["qty"],
                r["from_location"], r["to_location"], r["reference"] or "",
                r["user_id"], r["detail"] or "",
            )
            for r in rows
        ]
