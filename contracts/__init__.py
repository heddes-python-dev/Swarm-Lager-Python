"""Public contracts (interfaces) between Swarm Lager packages.

Import only from here when wiring optional plugins — never reach into
another package's private modules.
"""

from contracts.hardware import HardwarePort
from contracts.inventory import InventoryPort
from contracts.learning import LearningPort
from contracts.persistence import AuditPort, RunStorePort
from contracts.simulation import SimulationPort

__all__ = [
    "HardwarePort",
    "InventoryPort",
    "LearningPort",
    "AuditPort",
    "RunStorePort",
    "SimulationPort",
]
