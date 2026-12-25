"""Warehouse business operations: receive, issue, transfer, adjust, count."""

from __future__ import annotations

from data import ITEMS
from models import Item
from wms_models import Article, Location, Movement, utc_now
from wms_store import WmsStore


DEFAULT_ARTICLES = [
    Article("SENSOR", "ESP32 Sensor", "Stk", 25, 110, 80, 35, "small", 10, "#35e0c1"),
    Article("FILAMENT", "PETG Filament", "Stk", 1150, 220, 220, 100, "standard", 4, "#ffc857"),
    Article("PSU", "24V Netzteil", "Stk", 600, 180, 120, 60, "small", 5, "#7da7ff"),
    Article("KABEL", "USB-C Kabel", "Stk", 40, 200, 150, 40, "standard", 20, "#c58cff"),
]


def default_locations() -> list[Location]:
    locs: list[Location] = [
        Location("WE-01", "WE", note="Wareneingang"),
        Location("WA-01", "WA", note="Warenausgang"),
        Location("Q-01", "QUARANTÄNE", note="Sperrlager"),
    ]
    for row, letter in enumerate("ABCD"):
        for col in range(1, 5):
            locs.append(Location(
                f"{letter}-{col}", "LAGER", aisle=letter, rack=str(col), level=1,
                capacity_qty=50, capacity_g=25000,
            ))
    return locs


class WmsService:
    def __init__(self, store: WmsStore):
        self.store = store
        self.store.seed_defaults(DEFAULT_ARTICLES, default_locations())
        self.sync_sim_items()

    def sync_sim_items(self) -> None:
        """Keep simulation ITEMS dict aligned with article master."""
        for a in self.store.list_articles(active_only=True):
            current = ITEMS.get(a.sku)
            ITEMS[a.sku] = Item(
                a.sku, a.name, current.demand if current else 1.0,
                a.color, a.weight_g, a.dims(), a.tote_type,
            )

    # ----- master data ------------------------------------------------------
    def save_article(self, article: Article) -> None:
        if not article.sku.strip():
            raise ValueError("SKU darf nicht leer sein.")
        article.sku = article.sku.strip().upper()
        if not article.name.strip():
            raise ValueError("Artikelname darf nicht leer sein.")
        self.store.upsert_article(article)
        self.sync_sim_items()

    def save_location(self, location: Location) -> None:
        if not location.location_id.strip():
            raise ValueError("Lagerort-ID darf nicht leer sein.")
        location.location_id = location.location_id.strip().upper()
        self.store.upsert_location(location)

    # ----- stock operations -------------------------------------------------
    def receive(
        self, sku: str, qty: int, to_location: str,
        reference: str = "", user_id: str | None = None,
    ) -> str:
        qty = self._positive(qty)
        self._require_article(sku)
        self._require_location(to_location)
        current = self.store.stock_qty(sku, to_location)
        self.store.set_stock(sku, to_location, current + qty)
        self.store.add_movement(Movement(
            None, utc_now(), "RECEIVE", sku, qty, None, to_location,
            reference, user_id, "Wareneingang",
        ))
        return f"Wareneingang {qty}× {sku} → {to_location}"

    def issue(
        self, sku: str, qty: int, from_location: str,
        reference: str = "", user_id: str | None = None,
    ) -> str:
        qty = self._positive(qty)
        self._require_article(sku)
        self._require_location(from_location)
        current = self.store.stock_qty(sku, from_location)
        if current < qty:
            raise ValueError(f"Zu wenig Bestand an {from_location}: {current} < {qty}")
        self.store.set_stock(sku, from_location, current - qty)
        self.store.add_movement(Movement(
            None, utc_now(), "ISSUE", sku, qty, from_location, None,
            reference, user_id, "Warenausgang",
        ))
        return f"Warenausgang {qty}× {sku} von {from_location}"

    def transfer(
        self, sku: str, qty: int, from_location: str, to_location: str,
        reference: str = "", user_id: str | None = None,
    ) -> str:
        qty = self._positive(qty)
        if from_location == to_location:
            raise ValueError("Quell- und Zielort dürfen nicht identisch sein.")
        self._require_article(sku)
        self._require_location(from_location)
        self._require_location(to_location)
        current = self.store.stock_qty(sku, from_location)
        if current < qty:
            raise ValueError(f"Zu wenig Bestand an {from_location}: {current} < {qty}")
        self.store.set_stock(sku, from_location, current - qty)
        dest = self.store.stock_qty(sku, to_location)
        self.store.set_stock(sku, to_location, dest + qty)
        self.store.add_movement(Movement(
            None, utc_now(), "TRANSFER", sku, qty, from_location, to_location,
            reference, user_id, "Umlagerung",
        ))
        return f"Umlagerung {qty}× {sku}: {from_location} → {to_location}"

    def adjust(
        self, sku: str, location_id: str, new_qty: int,
        reference: str = "", user_id: str | None = None,
    ) -> str:
        if new_qty < 0:
            raise ValueError("Menge darf nicht negativ sein.")
        self._require_article(sku)
        self._require_location(location_id)
        old = self.store.stock_qty(sku, location_id)
        delta = new_qty - old
        self.store.set_stock(sku, location_id, new_qty)
        self.store.add_movement(Movement(
            None, utc_now(), "ADJUST", sku, abs(delta),
            location_id if delta < 0 else None,
            location_id if delta > 0 else None,
            reference, user_id, f"Korrektur {old} → {new_qty}",
        ))
        return f"Bestandskorrektur {sku} @ {location_id}: {old} → {new_qty}"

    def inventory_rows(self) -> list[dict]:
        """Flat stock list with article name and min_stock warning."""
        articles = {a.sku: a for a in self.store.list_articles()}
        rows = []
        for line in self.store.list_stock():
            art = articles.get(line.sku)
            total = self.store.stock_qty(line.sku)
            rows.append({
                "sku": line.sku,
                "name": art.name if art else line.sku,
                "location_id": line.location_id,
                "qty": line.qty,
                "reserved": line.reserved,
                "available": line.available,
                "min_stock": art.min_stock if art else 0,
                "below_min": bool(art and total < art.min_stock),
                "unit": art.unit if art else "Stk",
            })
        return rows

    def understock(self) -> list[tuple[str, int, int]]:
        """(sku, total_qty, min_stock) where total < min."""
        result = []
        for a in self.store.list_articles(active_only=True):
            total = self.store.stock_qty(a.sku)
            if a.min_stock and total < a.min_stock:
                result.append((a.sku, total, a.min_stock))
        return result

    def seed_demo_stock(self) -> None:
        """Initial stock for first-time demo if stock table empty."""
        if self.store.list_stock():
            return
        demo = [
            ("SENSOR", "A-1", 20), ("SENSOR", "A-2", 10),
            ("FILAMENT", "B-1", 6), ("PSU", "B-2", 12),
            ("KABEL", "C-1", 40), ("KABEL", "C-2", 15),
        ]
        for sku, loc, qty in demo:
            self.store.set_stock(sku, loc, qty)
            self.store.add_movement(Movement(
                None, utc_now(), "RECEIVE", sku, qty, None, loc,
                "SEED", None, "Demo-Anfangsbestand",
            ))

    def _positive(self, qty: int) -> int:
        qty = int(qty)
        if qty <= 0:
            raise ValueError("Menge muss größer als 0 sein.")
        return qty

    def _require_article(self, sku: str) -> Article:
        art = self.store.get_article(sku)
        if not art or not art.active:
            raise ValueError(f"Unbekannter oder inaktiver Artikel: {sku}")
        return art

    def _require_location(self, location_id: str) -> Location:
        loc = self.store.get_location(location_id)
        if not loc or not loc.active:
            raise ValueError(f"Unbekannter oder inaktiver Lagerort: {location_id}")
        return loc
