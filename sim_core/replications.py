from statistics import mean, stdev


METRICS = (
    "tasks_per_minute", "p95_task_cycle_s", "human_utilization",
    "fleet_utilization", "estimated_energy_wh_per_task", "robot_downtime_s",
)


def aggregate(summaries: list[dict]) -> dict:
    result = {"runs": len(summaries), "metrics": {}}
    for key in METRICS:
        values = [row[key] for row in summaries if row.get(key) is not None]
        if not values:
            result["metrics"][key] = {"mean": None, "ci95_half_width": None, "samples": 0}
            continue
        margin = 1.96 * stdev(values) / len(values) ** 0.5 if len(values) > 1 else None
        result["metrics"][key] = {
            "mean": round(mean(values), 3),
            "ci95_half_width": round(margin, 3) if margin is not None else None,
            "samples": len(values),
        }
    return result


def paired_deltas(reference: list[dict], comparison: list[dict]) -> dict:
    result = {}
    for key in METRICS:
        pairs = [(right[key] - left[key]) for left, right in zip(reference, comparison)
                 if left.get(key) is not None and right.get(key) is not None]
        margin = 1.96 * stdev(pairs) / len(pairs) ** 0.5 if len(pairs) > 1 else None
        result[key] = {
            "mean_delta": round(mean(pairs), 3) if pairs else None,
            "ci95_half_width": round(margin, 3) if margin is not None else None,
            "paired_runs": len(pairs),
        }
    return result
