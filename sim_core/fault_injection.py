"""Fault-injection strategies for demos and HIL.

Simulation stays master. Faults change bot/state immediately and optionally
emit hardware telemetry so the same path works in SIM_ONLY and later HIL.

Strategies (presentation-oriented):
  STALL          – Bot remains blocked (path/gripper jam)
  LOW_BATTERY    – Force reserve-level battery → charge request
  COMM_LOSS      – Watchdog / no ACK (adapter refuses new moves)
  PORT_BLOCKED   – Port sensor reports occupied / no bin
  TRAFFIC_JAM    – Artificial extra wait on next reservation
  LIFT_JAM       – Vertical axis error during lift/drop
  RANDOM_MTBF    – Trigger one stochastic failure now (same as reliability)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class FaultKind(str, Enum):
    STALL = "STALL"
    LOW_BATTERY = "LOW_BATTERY"
    COMM_LOSS = "COMM_LOSS"
    PORT_BLOCKED = "PORT_BLOCKED"
    TRAFFIC_JAM = "TRAFFIC_JAM"
    LIFT_JAM = "LIFT_JAM"
    RANDOM_MTBF = "RANDOM_MTBF"


@dataclass
class ActiveFault:
    kind: str
    bot_id: str | None = None
    duration_s: float = 0.0          # 0 = until cleared
    started_s: float = 0.0
    extra: dict[str, Any] = field(default_factory=dict)


class FaultInjector:
    """Central place to inject, tick and clear demo faults."""

    def __init__(self, core):
        self.core = core
        self.active: list[ActiveFault] = []
        self.history: list[dict] = []

    # ------------------------------------------------------------------ API
    def inject(self, kind: str | FaultKind, bot_id: str | None = None,
               duration_s: float = 30.0, **extra) -> ActiveFault:
        kind = kind.value if isinstance(kind, FaultKind) else kind
        bot = self._resolve_bot(bot_id)
        fault = ActiveFault(
            kind=kind,
            bot_id=bot.bot_id if bot else bot_id,
            duration_s=max(0.0, duration_s),
            started_s=self.core.sim_time_s,
            extra=dict(extra),
        )
        self._apply(fault, bot)
        self.active.append(fault)
        self.history.append({
            "time_s": self.core.sim_time_s,
            "kind": kind,
            "bot_id": fault.bot_id,
            "duration_s": duration_s,
            **extra,
        })
        self.core.emit(
            "fault_injected",
            fault=kind,
            actor=fault.bot_id,
            duration_s=duration_s,
            **extra,
        )
        # Mirror to hardware adapter when present
        hw = getattr(self.core, "hardware", None)
        if hw is not None:
            hw.inject_fault(kind, bot_id=fault.bot_id)
        return fault

    def clear(self, kind: str | None = None, bot_id: str | None = None) -> int:
        kept, cleared = [], 0
        for f in self.active:
            match = (kind is None or f.kind == kind) and (bot_id is None or f.bot_id == bot_id)
            if match:
                self._release(f)
                cleared += 1
                self.core.emit("fault_cleared", fault=f.kind, actor=f.bot_id)
            else:
                kept.append(f)
        self.active = kept
        hw = getattr(self.core, "hardware", None)
        if hw is not None and hasattr(hw, "clear_fault") and cleared:
            hw.clear_fault()
        return cleared

    def tick(self, sim_time_s: float) -> None:
        still = []
        for f in self.active:
            if f.duration_s > 0 and sim_time_s >= f.started_s + f.duration_s:
                self._release(f)
                self.core.emit("fault_cleared", fault=f.kind, actor=f.bot_id, reason="expired")
            else:
                still.append(f)
        self.active = still

    def is_blocked(self, bot_id: str) -> bool:
        """True if bot must not accept new motion commands."""
        blocking = {FaultKind.STALL.value, FaultKind.COMM_LOSS.value, FaultKind.LIFT_JAM.value}
        return any(f.bot_id == bot_id and f.kind in blocking for f in self.active)

    def port_blocked(self) -> bool:
        return any(f.kind == FaultKind.PORT_BLOCKED.value for f in self.active)

    def traffic_penalty_s(self) -> float:
        for f in self.active:
            if f.kind == FaultKind.TRAFFIC_JAM.value:
                return float(f.extra.get("extra_wait_s", 8.0))
        return 0.0

    # -------------------------------------------------------------- effects
    def _resolve_bot(self, bot_id: str | None):
        bots = self.core.state.bots
        if bot_id:
            return next((b for b in bots if b.bot_id == bot_id), bots[0] if bots else None)
        # Prefer a busy bot for more visible demos
        busy = next((b for b in bots if b.busy > 0), None)
        return busy or (bots[0] if bots else None)

    def _apply(self, fault: ActiveFault, bot) -> None:
        kind = fault.kind
        if bot is None:
            return
        if kind == FaultKind.STALL.value:
            hold = max(1, int(fault.duration_s) if fault.duration_s else 30)
            bot.failure_remaining = max(bot.failure_remaining, hold)
            bot.busy = max(bot.busy, hold)
            bot.failure_count += 1
        elif kind == FaultKind.LOW_BATTERY.value:
            reserve = int(self.core.model["battery"]["reserve_pct"])
            bot.battery = min(bot.battery, reserve)
            bot.battery_wh = bot.battery / 100 * self.core.model["battery"]["capacity_wh"]
            bot.charge_requested = True
        elif kind == FaultKind.COMM_LOSS.value:
            # Adapter refuses moves; sim marks bot unavailable briefly
            hold = max(1, int(fault.duration_s) if fault.duration_s else 20)
            bot.busy = max(bot.busy, hold)
        elif kind == FaultKind.LIFT_JAM.value:
            hold = max(1, int(fault.duration_s) if fault.duration_s else 25)
            bot.failure_remaining = max(bot.failure_remaining, hold)
            bot.busy = max(bot.busy, hold)
            bot.failure_count += 1
        elif kind == FaultKind.PORT_BLOCKED.value:
            self.core.state.last_event = "Port blockiert (Fault-Injection)."
        elif kind == FaultKind.TRAFFIC_JAM.value:
            self.core.state.traffic_jams += 1
            self.core.state.last_event = "Verkehrsstau injiziert."
        elif kind == FaultKind.RANDOM_MTBF.value:
            from sim_core.reliability import maybe_fail
            # Force high probability by long mission window
            maybe_fail(self.core, bot, mission_s=1e9)

    def _release(self, fault: ActiveFault) -> None:
        if fault.kind == FaultKind.PORT_BLOCKED.value:
            self.core.state.last_event = "Port wieder frei."
        # STALL / LIFT_JAM / COMM_LOSS release via normal failure_remaining countdown
