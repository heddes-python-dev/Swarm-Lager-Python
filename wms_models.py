"""Domain models for real warehouse master data and stock."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


@dataclass
class Article:
    sku: str
    name: str
    unit: str = "Stk"
    weight_g: int = 0
    length_mm: int = 0
    width_mm: int = 0
    height_mm: int = 0
    tote_type: str = "standard"
    min_stock: int = 0
    color: str = "#35e0c1"
    active: bool = True
    note: str = ""

    def dims(self) -> tuple[int, int, int]:
        return (self.length_mm, self.width_mm, self.height_mm)


@dataclass
class Location:
    location_id: str          # e.g. A-1, G1-2, WE-01
    zone: str = "LAGER"       # LAGER | WE | WA | QUARANTÄNE
    aisle: str = ""
    rack: str = ""
    level: int = 1
    capacity_qty: int = 100
    capacity_g: int = 25000
    active: bool = True
    note: str = ""


@dataclass
class StockLine:
    sku: str
    location_id: str
    qty: int
    reserved: int = 0

    @property
    def available(self) -> int:
        return max(0, self.qty - self.reserved)


@dataclass
class Movement:
    movement_id: int | None
    created_at: str
    kind: str                 # RECEIVE | ISSUE | TRANSFER | ADJUST | COUNT
    sku: str
    qty: int
    from_location: str | None
    to_location: str | None
    reference: str = ""
    user_id: str | None = None
    detail: str = ""
