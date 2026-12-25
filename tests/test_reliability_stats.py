"""MTBF / MTTR statistics: MLE, censoring, confidence intervals."""

import copy
import math

from data import new_game_state
from sim_core.config import default_model
from sim_core.core import SimulationCore
from sim_core.events import EventBus
from sim_core.reliability import (
    _mtbf_ci_hours,
    maybe_fail,
    reliability_summary,
)


def test_maybe_fail_records_sample_and_exposure():
    model = copy.deepcopy(default_model())
    model["reliability"]["mtbf_hours"] = 1e-12
    core = SimulationCore(new_game_state(), model=model, events=EventBus())
    bot = core.state.bots[0]
    repair = maybe_fail(core, bot, mission_s=60)
    assert repair > 0
    assert len(core.failure_samples) == 1
    assert core.exposure_s == 60
    assert core.failure_samples[0]["mttr_s"] == repair
    assert "tbf_s" in core.failure_samples[0]


def test_exposure_accumulates_on_survival():
    model = copy.deepcopy(default_model())
    model["reliability"]["mtbf_hours"] = 1e9  # almost never fail
    core = SimulationCore(new_game_state(), model=model)
    bot = core.state.bots[0]
    for _ in range(5):
        maybe_fail(core, bot, mission_s=10)
    assert core.exposure_s == 50
    assert sum(b.failure_count for b in core.state.bots) == 0
    stats = reliability_summary(core)
    assert stats["censored"] is True
    assert stats["observed_mtbf_hours"] == round(50 / 3600, 4)


def test_reliability_summary_no_failures():
    core = SimulationCore(new_game_state())
    core.start()
    for _ in range(25):
        core.advance(0.2)
    stats = reliability_summary(core)
    assert stats["bot_failures"] == 0
    assert stats["availability"] == 1.0
    assert stats["lambda_per_hour"] == 0.0
    assert stats["modeled_mtbf_hours"] == core.model["reliability"]["mtbf_hours"]


def test_reliability_summary_with_forced_failures():
    model = copy.deepcopy(default_model())
    model["reliability"]["mtbf_hours"] = 1e-12
    model["reliability"]["mttr_seconds"] = [10, 15, 20]
    core = SimulationCore(new_game_state(), model=model, events=EventBus())
    core.start()
    bot = core.state.bots[0]
    plan = core.fleet.plan(bot, None, 2, 0)
    core.fleet.start_route(bot, [plan], 2)
    for _ in range(50):
        core.advance(0.2)
    summary = core.summary()
    assert summary["bot_failures"] >= 1
    assert summary["observed_mttr_s"] is not None
    assert 10 <= summary["observed_mttr_s"] <= 20
    assert summary["robot_downtime_s"] > 0
    assert 0 < summary["availability"] < 1.0
    assert summary["exposure_s"] > 0
    assert summary["observed_mtbf_ci95_low_hours"] is not None
    assert summary["censored"] is False


def test_observed_mtbf_decreases_with_more_failures():
    model = copy.deepcopy(default_model())
    model["reliability"]["mtbf_hours"] = 1e-12
    model["reliability"]["mttr_seconds"] = [5, 5, 5]
    core = SimulationCore(new_game_state(), model=model)
    bot = core.state.bots[0]
    maybe_fail(core, bot, 3600)  # 1 h, 1 fail → MTBF ≈ 1 h
    one = reliability_summary(core)["observed_mtbf_hours"]
    maybe_fail(core, bot, 100)   # +100 s, 2 fails → MTBF drops
    two = reliability_summary(core)["observed_mtbf_hours"]
    assert one is not None and two is not None
    assert two < one


def test_mtbf_ci_with_failures():
    low, high = _mtbf_ci_hours(exposure_s=36000, failures=4)  # 10 h, 4 fails
    assert low is not None and high is not None
    point = (36000 / 4) / 3600  # 2.5 h
    assert low < point < high


def test_mtbf_ci_zero_failures_only_lower():
    low, high = _mtbf_ci_hours(exposure_s=3600, failures=0)
    assert low is not None and low > 0
    assert high is None  # unbounded upper


def test_per_bot_mtbf():
    model = copy.deepcopy(default_model())
    model["reliability"]["mtbf_hours"] = 1e-12
    core = SimulationCore(new_game_state(), model=model)
    bot = core.state.bots[0]
    maybe_fail(core, bot, 120)
    stats = reliability_summary(core)
    pb = stats["per_bot_failures"][bot.bot_id]
    assert pb["failures"] == 1
    assert pb["exposure_s"] == 120
    assert pb["observed_mtbf_hours"] == round(120 / 3600, 4)


def test_availability_model():
    core = SimulationCore(new_game_state())
    stats = reliability_summary(core)
    mtbf_s = stats["modeled_mtbf_hours"] * 3600
    mttr = stats["modeled_mttr_s"]
    expected = round(mtbf_s / (mtbf_s + mttr), 4)
    assert stats["availability_model"] == expected
