"""Composition root helpers — enable only needed plugins."""

from __future__ import annotations

from contracts.registry import AppContext, CATALOG
from learning import LearningState
from persistence import Store
from wms_service import WmsService
from wms_store import WmsStore


def build_context(
    *,
    enable_wms: bool = True,
    enable_learning: bool = True,
    enable_sim: bool = True,
) -> AppContext:
    """Wire ports. Callers that need only WMS can disable sim."""
    store = Store()
    ctx = AppContext(
        audit=store,
        runs=store,
        plugins={
            "kernel": True,
            "wms": enable_wms,
            "sim": enable_sim,
            "ai": enable_learning,
            "desktop": True,
            "hardware": False,
        },
    )
    if enable_wms:
        wms = WmsService(WmsStore(store.path))
        wms.seed_demo_stock()
        ctx.inventory = wms
    if enable_learning:
        ctx.learning = store.load_learning_state()
    return ctx


def catalog_text() -> str:
    lines = ["Zubuchbare Module:"]
    for spec in CATALOG:
        flag = "PFLICHT" if spec.required else ("an" if spec.enabled else "optional/aus")
        lines.append(f"  · {spec.name}: {spec.description} [{flag}]")
    return "\n".join(lines)
