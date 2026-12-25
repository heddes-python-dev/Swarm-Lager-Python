"""Simulation runtime port — swarm / robotics engine."""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class SimulationPort(Protocol):
    """Time-stepped warehouse robotics simulation."""

    def start(self) -> None: ...

    def advance(self, dt_s: float) -> None: ...

    @property
    def state(self) -> Any: ...
