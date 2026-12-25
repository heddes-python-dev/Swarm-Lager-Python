import json
import copy
import math
import tempfile
import unittest
from pathlib import Path

from data import new_game_state
from models import Bin
from sim_core.battery import charge_rate
from sim_core.config import default_model
from sim_core.core import SimulationCore
from sim_core.events import EventBus, JsonlWriter
from sim_core.motion import travel_seconds
from sim_core.traffic import ReservationTable
from warehouse import preview_rebalance, rebalance


def simulate(seed, step, autonomy=0):
    state = new_game_state()
    state.policy.seed = seed
    state.policy.shift_minutes = 1
    state.policy.autonomy = autonomy
    events = []
    bus = EventBus()
    bus.subscribe(lambda event: events.append((event.time_s, event.kind, event.data)))
    core = SimulationCore(state, events=bus, auto_humans=True)
    core.start()
    while state.running:
        core.advance(step)
    return core.summary(), events


class SimulationCoreTests(unittest.TestCase):
    def test_same_seed_and_different_external_steps_replay_identically(self):
        self.assertEqual(simulate(431, 0.2), simulate(431, 1.0))
        self.assertNotEqual(simulate(431, 0.2), simulate(432, 0.2))
        _, assisted = simulate(431, 0.2, 35)
        _, autonomous = simulate(431, 0.2, 80)
        arrivals = lambda events: [
            row for row in events if row[1] == "task_arrived"
            and row[2].get("source") != "process"
        ]
        self.assertEqual(arrivals(assisted), arrivals(autonomous))
        service_times = lambda events: {
            (row[2]["task_id"], row[2]["actor"]): row[2]["service_s"]
            for row in events if row[1] == "task_started"
        }
        shared = set(service_times(assisted)) & set(service_times(autonomous))
        self.assertTrue(shared)
        self.assertEqual(
            {key: service_times(assisted)[key] for key in shared},
            {key: service_times(autonomous)[key] for key in shared},
        )

    def test_slotting_moves_only_when_forecast_savings_exceed_cost(self):
        state = new_game_state()
        state.policy.seed = 42
        state.seconds = 180
        state.stacks[5] = [Bin("PSU", 1, "small"), Bin("SENSOR", 1, "small")]
        self.assertIsNone(rebalance(state))
        state.stacks[5] = [Bin("SENSOR", 1, "small"), Bin("PSU", 1, "small")]
        self.assertEqual(rebalance(state), 5)
        self.assertGreater(state.relocation_roi_seconds, 0)

    def test_benchmark_events_are_jsonl(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "events.jsonl"
            bus = EventBus()
            with JsonlWriter(path) as writer:
                bus.subscribe(writer)
                state = new_game_state()
                state.policy.shift_minutes = 1
                SimulationCore(state, seed=7, events=bus, auto_humans=True).run()
            records = [json.loads(line) for line in path.read_text().splitlines()]
        self.assertEqual(records[0]["kind"], "shift_started")
        self.assertEqual(records[-1]["kind"], "shift_finished")

    def test_motion_profile_includes_acceleration_and_braking(self):
        self.assertEqual(travel_seconds(1, 2, 1), 2)
        self.assertEqual(travel_seconds(10, 2, 1), 7)

    def test_conflicting_routes_get_non_overlapping_time_windows(self):
        model = default_model()["motion"]["grid"]
        table = ReservationTable()
        first = table.plan("BOT-1", None, 3, 0, model, 1)
        second = table.plan("BOT-2", None, 3, 0, model, 1)
        self.assertGreater(second.wait_s, 0)
        self.assertGreaterEqual(second.arrival_s, first.arrival_s)

    def test_charging_rate_tapers_above_cv_threshold(self):
        model = default_model()["battery"]
        low = charge_rate(500, model["capacity_wh"], model)
        high = charge_rate(900, model["capacity_wh"], model)
        self.assertLess(high, low)
        self.assertGreater(high, 0)

    def test_low_mtbf_inserts_repair_time_in_route(self):
        model = copy.deepcopy(default_model())
        model["reliability"]["mtbf_hours"] = 0.0000000001
        state = new_game_state()
        bus = EventBus()
        core = SimulationCore(state, model=model, events=bus)
        bot = state.bots[0]
        plan = core.fleet.plan(bot, None, 1, 0)
        _, repair_s = core.fleet.start_route(bot, [plan], 1)
        self.assertGreater(repair_s, 0)
        self.assertGreater(bot.busy, math.ceil(plan.arrival_s))
        self.assertIn("bot_failure", [event.kind for event in bus.history])

    def test_charger_capacity_limits_active_chargers(self):
        core = SimulationCore(new_game_state())
        for bot in core.state.bots[:2]:
            bot.battery = 10
            bot.battery_wh = 100
            bot.charge_approved = True
        core.fleet.charger.dispatch()
        self.assertEqual(sum(bot.charging for bot in core.state.bots), 1)
        self.assertEqual(sum(bot.charge_approved for bot in core.state.bots), 1)

    def test_manual_task_log_names_employee_and_robot(self):
        state = new_game_state()
        core = SimulationCore(state, events=EventBus())
        core.start()
        task = next(task for task in state.queue if task.kind == "PICK")
        core.begin_manual(task, "human")
        event = next(item for item in core.events.history if item.kind == "task_started")
        self.assertEqual(event.data["resource"], "EMP-1")
        self.assertTrue(event.data["bot"].startswith("BOT-"))

    def test_relocation_applies_only_when_reserved_trip_finishes(self):
        state = new_game_state()
        state.policy.seed = 42
        state.seconds = 180
        state.stacks[5] = [Bin("SENSOR", 1, "small"), Bin("PSU", 1, "small")]
        core = SimulationCore(state)
        candidate = preview_rebalance(state, core.model)
        before = tuple(item.sku for item in state.stacks[5])
        core.fleet.relocate(candidate)
        self.assertEqual(tuple(item.sku for item in state.stacks[5]), before)
        self.assertEqual(state.relocations, 0)
        while state.bots[0].busy:
            core.sim_time_s += 1
            core.fleet.tick()
        self.assertNotEqual(tuple(item.sku for item in state.stacks[5]), before)
        self.assertEqual(state.relocations, 1)


if __name__ == "__main__":
    unittest.main()
