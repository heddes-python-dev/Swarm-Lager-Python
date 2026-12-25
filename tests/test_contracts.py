"""Contract / plugin registry smoke tests."""

from contracts.inventory import InventoryPort
from contracts.registry import CATALOG, AppContext
from learning import LearningState
from wms_service import WmsService
from wms_store import WmsStore


def test_wms_service_is_inventory_port(tmp_path):
    svc = WmsService(WmsStore(tmp_path / "c.db"))
    assert isinstance(svc, InventoryPort)


def test_learning_state_has_port_methods():
    ls = LearningState()
    assert callable(ls.record)
    assert callable(ls.phase_label)
    assert ls.suggested_autonomy_delta() == 0


def test_catalog_has_required_kernel():
    names = {s.name for s in CATALOG}
    assert "kernel" in names and "wms" in names and "sim" in names


def test_app_context_flags():
    ctx = AppContext(plugins={"wms": True, "sim": False})
    assert ctx.has("wms")
    assert not ctx.has("sim")
