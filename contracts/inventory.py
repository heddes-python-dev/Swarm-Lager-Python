"""Inventory / WMS port — article, location, stock movements."""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class InventoryPort(Protocol):
    """Master data + stock operations for real warehouse management."""

    def save_article(self, article: object) -> None: ...

    def save_location(self, location: object) -> None: ...

    def receive(
        self, sku: str, qty: int, to_location: str,
        reference: str = "", user_id: str | None = None,
    ) -> str: ...

    def issue(
        self, sku: str, qty: int, from_location: str,
        reference: str = "", user_id: str | None = None,
    ) -> str: ...

    def transfer(
        self, sku: str, qty: int, from_location: str, to_location: str,
        reference: str = "", user_id: str | None = None,
    ) -> str: ...

    def inventory_rows(self) -> list[dict]: ...

    def understock(self) -> list[tuple[str, int, int]]: ...
