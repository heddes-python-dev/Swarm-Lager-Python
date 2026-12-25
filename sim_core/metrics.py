"""Run summary and percentile helpers."""

from __future__ import annotations

import math

from sim_core.reliability import reliability_summary


def _percentile(values: list[float], percentage: float):
    if not values:
        return None
    ordered = sorted(values)
    index = max(0, math.ceil(percentage * len(ordered)) - 1)
    return round(ordered[index], 2)


def summarize(core) -> dict:
    state = core.state
    duration = max(1, core.elapsed_s)
    completed = state.completed
    energy_wh = sum(bot.energy for bot in state.bots)
    reliability = reliability_summary(core)
    return {
        "seed": core.seed,
        "system": state.system_key,
        "model": core.model["name"],
        "evidence": core.model["provenance"]["status"],
        "autonomy": state.policy.autonomy,
        "elapsed_s": core.elapsed_s,
        "completed_tasks": completed,
        "queued_tasks": len(state.queue),
        "in_progress_tasks": len(core.work.pending),
        "missed_tasks": state.missed,
        "human_tasks": state.human_tasks,
        "robot_tasks": state.robot_tasks,
        "ai_assignments": state.ai_assignments,
        "tasks_per_minute": round(completed / (duration / 60), 2),
        "mean_cycle_s": round(sum(core.work.cycle_times) / len(core.work.cycle_times), 2)
        if core.work.cycle_times else None,
        "p95_task_cycle_s": _percentile(core.work.cycle_times, 0.95),
        "human_utilization": round(core.human_busy_seconds / duration, 3),
        "fleet_utilization": round(core.robot_busy_seconds / (duration * len(state.bots)), 3),
        "relocations": state.relocations,
        "relocations_per_pick": round(state.relocations / core.work.completed_picks, 3)
        if core.work.completed_picks else 0,
        "relocation_roi_seconds": round(state.relocation_roi_seconds, 2),
        "relocation_cost_seconds": round(state.relocation_cost_seconds, 2),
        "estimated_energy_wh": round(energy_wh, 2),
        "estimated_energy_wh_per_task": round(energy_wh / completed, 2) if completed else None,
        # Reliability / MTBF block
        "bot_failures": reliability["bot_failures"],
        "robot_downtime_s": reliability["robot_downtime_s"],
        "modeled_mtbf_hours": reliability["modeled_mtbf_hours"],
        "observed_mtbf_hours": reliability["observed_mtbf_hours"],
        "observed_mtbf_ci95_low_hours": reliability["observed_mtbf_ci95_low_hours"],
        "observed_mtbf_ci95_high_hours": reliability["observed_mtbf_ci95_high_hours"],
        "modeled_mttr_s": reliability["modeled_mttr_s"],
        "observed_mttr_s": reliability["observed_mttr_s"],
        "mean_tbf_s": reliability["mean_tbf_s"],
        "lambda_per_hour": reliability["lambda_per_hour"],
        "availability": reliability["availability"],
        "availability_model": reliability["availability_model"],
        "failure_rate_per_hour": reliability["failure_rate_per_hour"],
        "fleet_operating_s": reliability["fleet_operating_s"],
        "exposure_s": reliability["exposure_s"],
        "failure_samples": reliability["failure_samples"],
        "censored": reliability["censored"],
        "active_reservations": sum(
            r["end_s"] > core.sim_time_s for r in core.fleet.table.reservations
        ),
    }
