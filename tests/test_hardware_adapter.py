"""Tests for the simulation hardware adapter (Mock)."""

from sim_core.hardware_adapter import (
    CommandKind,
    HwCommand,
    MockHardwareAdapter,
    TelemetryKind,
    make_move_command,
    slot_to_xy,
)


def test_slot_to_xy():
    assert slot_to_xy(0) == (0, 0)
    assert slot_to_xy(5, cols=4) == (1, 1)
    assert slot_to_xy(None) == (None, None)


def test_make_move_command():
    cmd = make_move_command("BOT-1", 5)
    assert cmd.kind == CommandKind.MOVE_TO.value
    assert cmd.bot_id == "BOT-1"
    assert cmd.slot == 5
    assert cmd.x == 1 and cmd.y == 1
    d = cmd.to_dict()
    assert d["kind"] == "MOVE_TO"
    assert "extra" not in d


def test_mock_instant_ack():
    received = []
    mock = MockHardwareAdapter(delay_s=0.0)
    mock.on_telemetry(received.append)

    cmd_id = mock.send(HwCommand(kind=CommandKind.MOVE_TO.value, bot_id="BOT-1", slot=3))
    assert cmd_id.startswith("cmd-")
    assert len(received) == 1
    assert received[0].kind == TelemetryKind.ACK.value

    mock.tick(0.0)
    kinds = [t.kind for t in received]
    assert TelemetryKind.POS_REACHED.value in kinds
    assert mock.mode() == "SIM_ONLY"


def test_mock_delayed_pos_reached():
    received = []
    mock = MockHardwareAdapter(delay_s=1.5)
    mock.on_telemetry(received.append)

    mock.send(HwCommand(kind=CommandKind.MOVE_TO.value, bot_id="BOT-2", slot=7))
    assert received[0].kind == TelemetryKind.ACK.value

    mock.tick(0.5)
    assert not any(t.kind == TelemetryKind.POS_REACHED.value for t in received)

    mock.tick(2.0)
    assert any(t.kind == TelemetryKind.POS_REACHED.value for t in received)


def test_fault_injection():
    received = []
    mock = MockHardwareAdapter()
    mock.on_telemetry(received.append)
    mock.inject_fault("STALL_ERROR", bot_id="BOT-1")
    assert mock.mode() == "FAULT_INJECTION"
    assert received[-1].kind == TelemetryKind.STALL_ERROR.value
    mock.clear_fault()
    assert mock.mode() == "SIM_ONLY"


def test_command_log_and_reset():
    mock = MockHardwareAdapter()
    mock.send(make_move_command("BOT-1", 2))
    mock.send(HwCommand(kind=CommandKind.SET_LED.value, color="green"))
    assert len(mock.command_log) == 2
    mock.reset()
    assert mock.command_log == []
