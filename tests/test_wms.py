"""Tests for warehouse master data and stock movements."""

from pathlib import Path

from data import ITEMS
from wms_models import Article, Location
from wms_service import WmsService
from wms_store import WmsStore


def _svc(tmp_path: Path) -> WmsService:
    return WmsService(WmsStore(tmp_path / "wms_test.db"))


def test_article_sync_preserves_simulation_demand(tmp_path):
    demand = ITEMS["SENSOR"].demand
    _svc(tmp_path)
    assert ITEMS["SENSOR"].demand == demand


def test_article_and_location_crud(tmp_path):
    s = _svc(tmp_path)
    s.save_article(Article("BOLT", "M8 Schraube", weight_g=12, min_stock=50))
    art = s.store.get_article("BOLT")
    assert art is not None and art.name.startswith("M8")
    s.save_location(Location("E-1", "LAGER", aisle="E", rack="1"))
    assert s.store.get_location("E-1") is not None


def test_receive_issue_transfer(tmp_path):
    s = _svc(tmp_path)
    s.receive("SENSOR", 10, "A-1", reference="PO-1")
    assert s.store.stock_qty("SENSOR", "A-1") == 10
    s.transfer("SENSOR", 4, "A-1", "B-1")
    assert s.store.stock_qty("SENSOR", "A-1") == 6
    assert s.store.stock_qty("SENSOR", "B-1") == 4
    s.issue("SENSOR", 3, "A-1")
    assert s.store.stock_qty("SENSOR", "A-1") == 3
    movs = s.store.list_movements(10)
    assert any(m.kind == "RECEIVE" for m in movs)
    assert any(m.kind == "TRANSFER" for m in movs)


def test_adjust_and_understock(tmp_path):
    s = _svc(tmp_path)
    s.save_article(Article("SENSOR", "ESP32 Sensor", min_stock=100, weight_g=25))
    s.adjust("SENSOR", "A-1", 5)
    assert s.store.stock_qty("SENSOR", "A-1") == 5
    under = s.understock()
    assert any(sku == "SENSOR" for sku, _, _ in under)


def test_issue_insufficient(tmp_path):
    s = _svc(tmp_path)
    try:
        s.issue("SENSOR", 999, "A-1")
        assert False, "expected ValueError"
    except ValueError:
        pass
