"""Article and location repository mixin."""

from __future__ import annotations

from wms_models import Article, Location


class MasterDataMixin:
    def list_articles(self, active_only: bool = False) -> list[Article]:
        sql = "SELECT * FROM articles"
        if active_only:
            sql += " WHERE active = 1"
        sql += " ORDER BY sku"
        with self.connect() as conn:
            rows = conn.execute(sql).fetchall()
        return [self._article(r) for r in rows]

    def get_article(self, sku: str) -> Article | None:
        with self.connect() as conn:
            r = conn.execute("SELECT * FROM articles WHERE sku = ?", (sku,)).fetchone()
        return self._article(r) if r else None

    def upsert_article(self, a: Article) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO articles
                (sku, name, unit, weight_g, length_mm, width_mm, height_mm,
                 tote_type, min_stock, color, active, note)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(sku) DO UPDATE SET
                    name=excluded.name, unit=excluded.unit, weight_g=excluded.weight_g,
                    length_mm=excluded.length_mm, width_mm=excluded.width_mm,
                    height_mm=excluded.height_mm, tote_type=excluded.tote_type,
                    min_stock=excluded.min_stock, color=excluded.color,
                    active=excluded.active, note=excluded.note
                """,
                (
                    a.sku, a.name, a.unit, a.weight_g, a.length_mm, a.width_mm,
                    a.height_mm, a.tote_type, a.min_stock, a.color,
                    1 if a.active else 0, a.note,
                ),
            )

    def deactivate_article(self, sku: str) -> None:
        with self.connect() as conn:
            conn.execute("UPDATE articles SET active = 0 WHERE sku = ?", (sku,))

    def list_locations(self, active_only: bool = False) -> list[Location]:
        sql = "SELECT * FROM locations"
        if active_only:
            sql += " WHERE active = 1"
        sql += " ORDER BY zone, location_id"
        with self.connect() as conn:
            rows = conn.execute(sql).fetchall()
        return [self._location(r) for r in rows]

    def get_location(self, location_id: str) -> Location | None:
        with self.connect() as conn:
            r = conn.execute(
                "SELECT * FROM locations WHERE location_id = ?", (location_id,),
            ).fetchone()
        return self._location(r) if r else None

    def upsert_location(self, loc: Location) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO locations
                (location_id, zone, aisle, rack, level, capacity_qty, capacity_g, active, note)
                VALUES (?,?,?,?,?,?,?,?,?)
                ON CONFLICT(location_id) DO UPDATE SET
                    zone=excluded.zone, aisle=excluded.aisle, rack=excluded.rack,
                    level=excluded.level, capacity_qty=excluded.capacity_qty,
                    capacity_g=excluded.capacity_g, active=excluded.active, note=excluded.note
                """,
                (
                    loc.location_id, loc.zone, loc.aisle, loc.rack, loc.level,
                    loc.capacity_qty, loc.capacity_g, 1 if loc.active else 0, loc.note,
                ),
            )

    @staticmethod
    def _article(r) -> Article:
        return Article(
            sku=r["sku"], name=r["name"], unit=r["unit"], weight_g=r["weight_g"],
            length_mm=r["length_mm"], width_mm=r["width_mm"], height_mm=r["height_mm"],
            tote_type=r["tote_type"], min_stock=r["min_stock"], color=r["color"],
            active=bool(r["active"]), note=r["note"] or "",
        )

    @staticmethod
    def _location(r) -> Location:
        return Location(
            location_id=r["location_id"], zone=r["zone"], aisle=r["aisle"],
            rack=r["rack"], level=r["level"], capacity_qty=r["capacity_qty"],
            capacity_g=r["capacity_g"], active=bool(r["active"]), note=r["note"] or "",
        )

    def seed_defaults(self, articles, locations) -> None:
        with self.connect() as conn:
            n_art = conn.execute("SELECT COUNT(*) AS n FROM articles").fetchone()["n"]
            n_loc = conn.execute("SELECT COUNT(*) AS n FROM locations").fetchone()["n"]
        if n_art == 0:
            for a in articles:
                self.upsert_article(a)
        if n_loc == 0:
            for loc in locations:
                self.upsert_location(loc)

