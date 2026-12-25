"""Stochastic bot failures (exponential MTBF) and statistical estimators.

Generative model
  P(fail during mission) = 1 - exp(-mission_s / MTBF_s)

Estimators (fleet-level)
  λ̂ = failures / exposure_s          (MLE under exponential)
  MTBF̂ = 1 / λ̂
  Right-censoring: runs without failure contribute exposure only
  95 % CI via chi-squared (Wilson–Hilferty approximation, stdlib-only)

Availability
  A_emp  = operating / (operating + downtime)
  A_model = MTBF / (MTBF + MTTR)      (steady-state, from model params)
"""

from __future__ import annotations

import math


def maybe_fail(core, bot, mission_s: float) -> int:
    """Draw a mission failure; always accumulates exposure for MTBF MLE."""
    mission_s = max(0.0, float(mission_s))
    _add_exposure(core, bot.bot_id, mission_s)

    mtbf_s = core.model["reliability"]["mtbf_hours"] * 3600
    if mtbf_s <= 0:
        return 0
    if core.failure_rng.random() >= 1 - math.exp(-mission_s / mtbf_s):
        return 0

    low, mode, high = core.model["reliability"]["mttr_seconds"]
    repair = math.ceil(core.failure_rng.triangular(low, high, mode))
    bot.failure_count += 1
    bot.failure_remaining = repair
    bot.busy += repair
    _record_failure(core, bot.bot_id, repair, mission_s)
    core.emit(
        "bot_failure",
        actor=bot.bot_id,
        mttr_s=repair,
        mtbf_hours=mtbf_s / 3600,
        mission_s=round(mission_s, 2),
    )
    return repair


# ---------------------------------------------------------------------------
# Book-keeping
# ---------------------------------------------------------------------------

def _ensure(core) -> None:
    if not hasattr(core, "failure_samples"):
        core.failure_samples = []
    if not hasattr(core, "exposure_s"):
        core.exposure_s = 0.0          # sum of mission durations (all bots)
    if not hasattr(core, "exposure_by_bot"):
        core.exposure_by_bot = {}


def _add_exposure(core, bot_id: str, mission_s: float) -> None:
    _ensure(core)
    core.exposure_s += mission_s
    core.exposure_by_bot[bot_id] = core.exposure_by_bot.get(bot_id, 0.0) + mission_s


def _record_failure(core, bot_id: str, mttr_s: int, mission_s: float) -> None:
    _ensure(core)
    prev = core.failure_samples[-1]["time_s"] if core.failure_samples else 0.0
    tbf_s = max(0.0, core.sim_time_s - prev)  # time between fleet failures
    core.failure_samples.append({
        "time_s": round(core.sim_time_s, 3),
        "bot_id": bot_id,
        "mttr_s": mttr_s,
        "mission_s": round(mission_s, 2),
        "tbf_s": round(tbf_s, 3),
    })


# ---------------------------------------------------------------------------
# Chi-squared quantile (Wilson–Hilferty) for CI without scipy
# ---------------------------------------------------------------------------

def _chi2_quantile(p: float, df: float) -> float:
    """Approximate χ²_p,ν via Wilson–Hilferty (good for df ≥ 1)."""
    if df <= 0:
        return 0.0
    # Standard normal quantiles (two-sided 95 % / one-sided helpers)
    z_table = {
        0.005: -2.576, 0.025: -1.960, 0.05: -1.645,
        0.95: 1.645, 0.975: 1.960, 0.995: 2.576,
    }
    z = z_table.get(round(p, 3))
    if z is None:
        # fallback linear interp between nearest
        z = 0.0 if p == 0.5 else (1.960 if p > 0.5 else -1.960)
    h = 2.0 / (9.0 * df)
    return max(0.0, df * (1.0 - h + z * math.sqrt(h)) ** 3)


def _mtbf_ci_hours(exposure_s: float, failures: int, alpha: float = 0.05) -> tuple:
    """Two-sided CI for exponential MTBF (hours), time-terminated test.

    failures=0 → only lower bound from χ² (upper = ∞).
    """
    if exposure_s <= 0:
        return None, None
    t_h = exposure_s / 3600
    if failures == 0:
        # P(no failure) = exp(-T/θ) → θ_lower = T / -ln(α)
        # equivalent: 2T / χ²_{1-α}(2)
        chi = _chi2_quantile(1 - alpha, 2)
        low = (2 * t_h / chi) if chi > 0 else None
        return (round(low, 4) if low else None), None
    # Standard: (2T/χ²_{1-α/2}(2r), 2T/χ²_{α/2}(2r))
    chi_hi = _chi2_quantile(1 - alpha / 2, 2 * failures)
    chi_lo = _chi2_quantile(alpha / 2, 2 * failures)
    low = (2 * t_h / chi_hi) if chi_hi > 0 else None
    high = (2 * t_h / chi_lo) if chi_lo > 0 else None
    return (
        round(low, 4) if low is not None else None,
        round(high, 4) if high is not None else None,
    )


# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------

def reliability_summary(core) -> dict:
    model = core.model["reliability"]
    modeled_mtbf_h = float(model["mtbf_hours"])
    low, mode, high = model["mttr_seconds"]
    modeled_mttr_s = float(mode)

    _ensure(core)
    samples = core.failure_samples
    total_failures = sum(bot.failure_count for bot in core.state.bots)
    downtime_s = float(core.failure_seconds)
    n_bots = max(1, len(core.state.bots))
    elapsed = max(0, core.elapsed_s)
    fleet_wall_s = elapsed * n_bots
    operating_s = max(0.0, fleet_wall_s - downtime_s)

    # Exposure-based MLE (aligned with generative model)
    exposure_s = float(core.exposure_s)
    if exposure_s <= 0 and operating_s > 0:
        exposure_s = operating_s  # fallback before any mission

    observed_mttr_s = None
    if samples:
        observed_mttr_s = round(sum(s["mttr_s"] for s in samples) / len(samples), 2)
    elif total_failures and downtime_s:
        observed_mttr_s = round(downtime_s / total_failures, 2)

    # Point estimates
    if total_failures > 0 and exposure_s > 0:
        observed_mtbf_h = round((exposure_s / total_failures) / 3600, 4)
        lambda_per_h = round(total_failures / (exposure_s / 3600), 6)
    elif total_failures == 0 and exposure_s > 0:
        observed_mtbf_h = round(exposure_s / 3600, 4)  # censored lower-bound style point
        lambda_per_h = 0.0
    else:
        observed_mtbf_h = None
        lambda_per_h = 0.0

    ci_low, ci_high = _mtbf_ci_hours(exposure_s, total_failures)

    # Mean time between failures from recorded intervals (fleet clock)
    tbf_values = [s["tbf_s"] for s in samples if s.get("tbf_s", 0) > 0]
    mean_tbf_s = round(sum(tbf_values) / len(tbf_values), 2) if tbf_values else None

    availability_emp = round(operating_s / fleet_wall_s, 4) if fleet_wall_s else 1.0
    mttr_for_a = observed_mttr_s if observed_mttr_s is not None else modeled_mttr_s
    mtbf_s_for_a = (observed_mtbf_h * 3600) if observed_mtbf_h else (modeled_mtbf_h * 3600)
    availability_model = round(mtbf_s_for_a / (mtbf_s_for_a + mttr_for_a), 4) if mtbf_s_for_a > 0 else None

    per_bot = {}
    for bot in core.state.bots:
        exp_b = core.exposure_by_bot.get(bot.bot_id, 0.0)
        fails = bot.failure_count
        mtbf_b = round((exp_b / fails) / 3600, 4) if fails and exp_b > 0 else (
            round(exp_b / 3600, 4) if exp_b > 0 else None
        )
        per_bot[bot.bot_id] = {
            "failures": fails,
            "exposure_s": round(exp_b, 2),
            "observed_mtbf_hours": mtbf_b,
            "down": bot.failure_remaining > 0,
        }

    return {
        "modeled_mtbf_hours": modeled_mtbf_h,
        "modeled_mttr_s": modeled_mttr_s,
        "modeled_mttr_range_s": [low, mode, high],
        "observed_mtbf_hours": observed_mtbf_h,
        "observed_mtbf_ci95_low_hours": ci_low,
        "observed_mtbf_ci95_high_hours": ci_high,
        "observed_mttr_s": observed_mttr_s,
        "mean_tbf_s": mean_tbf_s,
        "lambda_per_hour": lambda_per_h,
        "bot_failures": total_failures,
        "robot_downtime_s": round(downtime_s, 1),
        "fleet_operating_s": round(operating_s, 1),
        "exposure_s": round(exposure_s, 2),
        "availability": availability_emp,
        "availability_model": availability_model,
        "failure_rate_per_hour": lambda_per_h,
        "failure_samples": len(samples),
        "censored": total_failures == 0 and exposure_s > 0,
        "per_bot_failures": per_bot,
    }
