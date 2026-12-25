import argparse
import json

from data import new_game_state
from sim_core.config import load_model
from sim_core.core import SimulationCore
from sim_core.events import EventBus, JsonlWriter
from sim_core.replications import aggregate, paired_deltas
from systems import SYSTEMS


def _arguments():
    parser = argparse.ArgumentParser(description="Headless Swarm-Lager benchmark")
    parser.add_argument("--system", choices=SYSTEMS, default="autostore")
    parser.add_argument("--minutes", type=int, default=3)
    parser.add_argument("--interval", type=int, default=8)
    parser.add_argument("--autonomy", type=int, default=0)
    parser.add_argument("--compare-autonomy", help="Optional comma-separated A/B levels, e.g. 35,80")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--runs", type=int, default=1)
    parser.add_argument("--model", help="Optional calibrated model JSON")
    parser.add_argument("--output", default="runs/benchmark.jsonl")
    return parser.parse_args()


def main():
    args = _arguments()
    if not 1 <= args.minutes <= 10 or not 4 <= args.interval <= 20:
        raise SystemExit("--minutes must be 1–10 and --interval 4–20")
    levels = [args.autonomy]
    if args.compare_autonomy:
        try:
            levels.extend(int(value) for value in args.compare_autonomy.split(","))
        except ValueError as error:
            raise SystemExit("--compare-autonomy must contain comma-separated integers") from error
    levels = list(dict.fromkeys(levels))
    if any(not 0 <= level <= 100 for level in levels) or not 1 <= args.runs <= 1000:
        raise SystemExit("--autonomy must be 0–100 and --runs 1–1000")
    model = load_model(args.model) if args.model else None
    summaries = []
    comparisons = {}
    scenario_runs = {}
    bus = EventBus(retain_history=False)
    with JsonlWriter(args.output) as writer:
        bus.subscribe(writer)
        for autonomy in levels:
            scenario = []
            for run in range(args.runs):
                state = new_game_state(args.system)
                state.policy.shift_minutes = args.minutes
                state.policy.order_interval = args.interval
                state.policy.autonomy = autonomy
                state.policy.seed = args.seed + run
                core = SimulationCore(state, model=model, events=bus, auto_humans=True)
                summary = core.run()
                bus.publish(core.sim_time_s, "benchmark_summary", seed=core.seed, metrics=summary)
                summaries.append(summary)
                scenario.append(summary)
            comparisons[str(autonomy)] = aggregate(scenario)
            scenario_runs[str(autonomy)] = scenario
        baseline = scenario_runs[str(levels[0])]
        for autonomy in levels:
            label = str(autonomy)
            comparisons[label]["delta_vs_baseline"] = (
                paired_deltas(baseline, scenario_runs[label]) if autonomy != levels[0] else None
            )
        bus.publish(core.sim_time_s, "benchmark_comparison",
                    seeds=list(range(args.seed, args.seed + args.runs)), scenarios=comparisons)
    print(json.dumps({"output": args.output, "runs": summaries, "comparison": comparisons}, indent=2))


if __name__ == "__main__":
    main()
