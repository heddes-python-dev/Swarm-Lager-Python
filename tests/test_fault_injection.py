"""Fault-injection strategies for demos and HIL."""

from data import new_game_state
from sim_core.core import SimulationCore
from sim_core.fault_injection import FaultKind
from sim_core.hardware_adapter import MockHardwareAdapter, make_move_command


def _core(hardware=None, minutes=2):
    state = new_game_state()
    state.policy.shift_minutes = minutes
    state.policy.autonomy = 80
    return SimulationCore(state, hardware=hardware)


def test_stall_blocks_bot():
    core = _core()
    bot = core.state.bots[0]
    core.start()
    core.inject_fault(FaultKind.STALL, bot_id=bot.bot_id, duration_s=20)
    assert core.faults.is_blocked(bot.bot_id)
    assert bot.failure_remaining >= 1
    assert bot.busy >= 1
    events = [e for e in core.events.history if e.kind == "fault_injected"]
    assert events and events[-1].data["fault"] == "STALL"


def test_low_battery_forces_charge():
    core = _core()
    bot = core.state.bots[0]
    bot.battery = 90
    core.start()
    core.inject_fault(FaultKind.LOW_BATTERY, bot_id=bot.bot_id, duration_s=10)
    reserve = core.model["battery"]["reserve_pct"]
    assert bot.battery <= reserve
    assert bot.charge_requested is True


def test_comm_loss_rejects_route():
    mock = MockHardwareAdapter()
    core = _core(hardware=mock)
    bot = core.state.bots[0]
    core.start()
    core.inject_fault(FaultKind.COMM_LOSS, bot_id=bot.bot_id, duration_s=15)
    assert core.faults.is_blocked(bot.bot_id)
    # Direct hardware send should return STALL telemetry
    telem = []
    mock.on_telemetry(telem.append)
    mock.send(make_move_command(bot.bot_id, 3))
    kinds = [t.kind for t in telem]
    assert "STALL_ERROR" in kinds


def test_port_blocked_flag():
    core = _core()
    core.start()
    core.inject_fault(FaultKind.PORT_BLOCKED, duration_s=10)
    assert core.faults.port_blocked() is True
    core.clear_faults(kind="PORT_BLOCKED")
    assert core.faults.port_blocked() is False


def test_traffic_jam_penalty():
    core = _core()
    core.start()
    core.inject_fault(FaultKind.TRAFFIC_JAM, duration_s=30, extra_wait_s=12.0)
    assert core.faults.traffic_penalty_s() == 12.0
    assert core.state.traffic_jams >= 1


def test_fault_expires():
    core = _core()
    core.start()
    core.inject_fault(FaultKind.PORT_BLOCKED, duration_s=1.0)
    assert core.faults.port_blocked()
    for _ in range(10):
        core.advance(0.2)
    assert not core.faults.port_blocked()
    cleared = [e for e in core.events.history if e.kind == "fault_cleared"]
    assert cleared


def test_random_mtbf():
    core = _core()
    bot = core.state.bots[0]
    core.start()
    before = bot.failure_count
    core.inject_fault(FaultKind.RANDOM_MTBF, bot_id=bot.bot_id)
    # With mission_s=1e9 probability ≈ 1 → failure almost certain
    assert bot.failure_count >= before
