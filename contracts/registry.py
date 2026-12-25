"""Plugin registry: enable only the packages a deployment needs."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class PluginSpec:
    name: str
    package: str
    description: str
    required: bool = False
    enabled: bool = True


# Catalogue of installable / toggleable capabilities
CATALOG: list[PluginSpec] = [
    PluginSpec("kernel", "packages.kernel", "State models, events, shared types", required=True),
    PluginSpec("wms", "packages.wms", "Artikel, Lagerorte, Bestand, Buchungen"),
    PluginSpec("sim", "packages.sim", "Schwarm-Simulation, Bots, Traffic, Faults"),
    PluginSpec("ai", "packages.ai", "Policy, Autonomie, Lernphasen"),
    PluginSpec("desktop", "packages.desktop", "Tkinter Leitstand / WMS-UI"),
    PluginSpec("hardware", "sim_core.hardware_adapter", "HIL/Mock Hardware-Brücke", enabled=False),
]


@dataclass
class AppContext:
    """Composition root holds only ports that were registered."""

    inventory: Any | None = None
    simulation: Any | None = None
    learning: Any | None = None
    audit: Any | None = None
    runs: Any | None = None
    hardware: Any | None = None
    plugins: dict[str, bool] = field(default_factory=dict)

    def has(self, name: str) -> bool:
        return bool(self.plugins.get(name))
