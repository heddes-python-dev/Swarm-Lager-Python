"""Optional hardware / HIL bridge — not required for pure software WMS."""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class HardwarePort(Protocol):
    """Actuator/sensor bridge. Simulation stays source of truth."""

    def send(self, command: Any) -> None:
        """Enqueue command toward physical or mock device."""

    def poll(self) -> list[Any]:
        """Return telemetry / ACK messages since last poll."""

    def tick(self, sim_time_s: float) -> None:
        """Advance adapter clocks (mock delays, watchdogs)."""
