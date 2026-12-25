"""Hardware bridge for Digital Twin / HIL.

Simulation stays source of truth. This module only transports commands
and telemetry. MockHardwareAdapter lets you test the full flow in pure
simulation before any physical model is connected.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Callable


# ---------------------------------------------------------------------------
# Protocol (JSON-serialisable)
# ---------------------------------------------------------------------------

class CommandKind(str, Enum):
    MOVE_TO = "MOVE_TO"
    LIFT_BIN = "LIFT_BIN"
    DROP_BIN = "DROP_BIN"
    PORT_SIGNAL = "PORT_SIGNAL"
    SET_LED = "SET_LED"
    HOME = "HOME"
    STOP = "STOP"


class TelemetryKind(str, Enum):
    ACK = "ACK"
    POS_REACHED = "POS_REACHED"
    BIN_DETECTED = "BIN_DETECTED"
    STALL_ERROR = "STALL_ERROR"
    BATTERY_MV = "BATTERY_MV"
    PORT_STATUS = "PORT_STATUS"
    WATCHDOG = "WATCHDOG"


@dataclass(frozen=True)
class HwCommand:
    kind: str
    bot_id: str | None = None
    x: int | None = None
    y: int | None = None
    z: int | None = None
    slot: int | None = None
    state: str | None = None
    color: str | None = None
    cmd_id: str | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        d = {k: v for k, v in asdict(self).items() if v is not None and k != "extra"}
        if self.extra:
            d.update(self.extra)
        return d


@dataclass(frozen=True)
class HwTelemetry:
    kind: str
    bot_id: str | None = None
    cmd_id: str | None = None
    slot: int | None = None
    battery_mv: int | None = None
    message: str | None = None
    sim_time_s: float | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        d = {k: v for k, v in asdict(self).items() if v is not None and k != "extra"}
        if self.extra:
            d.update(self.extra)
        return d


# ---------------------------------------------------------------------------
# Abstract adapter
# ---------------------------------------------------------------------------

class HardwareAdapter(ABC):
    """Common interface. Swap Mock → Serial/MQTT without touching sim_core logic."""

    def __init__(self):
        self._listeners: list[Callable[[HwTelemetry], None]] = []
        self._cmd_seq = 0

    def next_cmd_id(self) -> str:
        self._cmd_seq += 1
        return f"cmd-{self._cmd_seq}"

    def on_telemetry(self, listener: Callable[[HwTelemetry], None]) -> None:
        self._listeners.append(listener)

    def _publish(self, telem: HwTelemetry) -> None:
        for fn in tuple(self._listeners):
            fn(telem)

    @abstractmethod
    def send(self, cmd: HwCommand) -> str:
        """Enqueue / transmit command. Returns cmd_id."""

    @abstractmethod
    def tick(self, sim_time_s: float) -> None:
        """Called every simulation step. Mock uses this for delayed ACKs."""

    @abstractmethod
    def mode(self) -> str:
        """SIM_ONLY | HIL | FAULT_INJECTION"""

    def inject_fault(self, kind: str = "STALL_ERROR", bot_id: str | None = None) -> None:
        """Optional: force a telemetry error (used by FAULT_INJECTION mode)."""
        self._publish(HwTelemetry(
            kind=TelemetryKind.STALL_ERROR.value,
            bot_id=bot_id,
            message=kind,
        ))


# ---------------------------------------------------------------------------
# Mock – pure simulation, no hardware
# ---------------------------------------------------------------------------

class MockHardwareAdapter(HardwareAdapter):
    """Immediate or time-delayed ACKs so the full command path is testable.

    delay_s=0 → instant POS_REACHED (fast SIM_ONLY).
    delay_s>0 → ACK at send time, POS_REACHED after delay (closer to real motors).
    """

    def __init__(self, delay_s: float = 0.0, auto_ack: bool = True):
        super().__init__()
        self.delay_s = max(0.0, delay_s)
        self.auto_ack = auto_ack
        # (absolute_ready_s | None, relative_delay, telem)
        self._pending: list[tuple[float | None, float, HwTelemetry]] = []
        self._log: list[HwCommand] = []
        self._fault_bot: str | None = None

    def mode(self) -> str:
        return "SIM_ONLY" if self._fault_bot is None else "FAULT_INJECTION"

    def send(self, cmd: HwCommand) -> str:
        cmd_id = cmd.cmd_id or self.next_cmd_id()
        recorded = HwCommand(
            kind=cmd.kind, bot_id=cmd.bot_id, x=cmd.x, y=cmd.y, z=cmd.z,
            slot=cmd.slot, state=cmd.state, color=cmd.color, cmd_id=cmd_id,
            extra=dict(cmd.extra),
        )
        self._log.append(recorded)

        # Active fault on this bot → refuse motion, emit STALL
        motion = {CommandKind.MOVE_TO.value, CommandKind.LIFT_BIN.value,
                  CommandKind.DROP_BIN.value, CommandKind.HOME.value}
        if (self._fault_bot is not None
                and (cmd.bot_id == self._fault_bot or self._fault_bot == "*")
                and cmd.kind in motion):
            self._publish(HwTelemetry(
                kind=TelemetryKind.STALL_ERROR.value,
                bot_id=cmd.bot_id,
                cmd_id=cmd_id,
                message="fault_active",
            ))
            return cmd_id

        if not self.auto_ack:
            return cmd_id

        self._publish(HwTelemetry(
            kind=TelemetryKind.ACK.value,
            bot_id=cmd.bot_id,
            cmd_id=cmd_id,
        ))

        if cmd.kind in motion:
            self._pending.append((None, self.delay_s, HwTelemetry(
                kind=TelemetryKind.POS_REACHED.value,
                bot_id=cmd.bot_id,
                cmd_id=cmd_id,
                slot=cmd.slot,
            )))
        return cmd_id

    def tick(self, sim_time_s: float) -> None:
        still = []
        for absolute, delay, telem in self._pending:
            if absolute is None:
                absolute = sim_time_s + delay
            if sim_time_s + 1e-9 >= absolute:
                self._publish(HwTelemetry(
                    kind=telem.kind,
                    bot_id=telem.bot_id,
                    cmd_id=telem.cmd_id,
                    slot=telem.slot,
                    sim_time_s=sim_time_s,
                ))
            else:
                still.append((absolute, delay, telem))
        self._pending = still

        # Continuous battery sample (optional, keeps HIL path warm)
        if int(sim_time_s * 5) % 5 == 0:  # ~every second
            self._publish(HwTelemetry(
                kind=TelemetryKind.BATTERY_MV.value,
                battery_mv=12000,
                sim_time_s=sim_time_s,
            ))

    def inject_fault(self, kind: str = "STALL_ERROR", bot_id: str | None = None) -> None:
        self._fault_bot = bot_id
        super().inject_fault(kind, bot_id)

    def clear_fault(self) -> None:
        self._fault_bot = None

    @property
    def command_log(self) -> list[HwCommand]:
        return list(self._log)

    def reset(self) -> None:
        self._pending.clear()
        self._log.clear()
        self._fault_bot = None
        self._cmd_seq = 0


# ---------------------------------------------------------------------------
# Helpers used by FleetManager / SimulationCore
# ---------------------------------------------------------------------------

def slot_to_xy(slot: int | None, cols: int = 4) -> tuple[int | None, int | None]:
    if slot is None:
        return None, None
    return slot % cols, slot // cols


def make_move_command(bot_id: str, slot: int | None, cols: int = 4,
                      cmd_id: str | None = None) -> HwCommand:
    x, y = slot_to_xy(slot, cols)
    return HwCommand(
        kind=CommandKind.MOVE_TO.value,
        bot_id=bot_id,
        x=x, y=y, slot=slot,
        cmd_id=cmd_id,
    )
