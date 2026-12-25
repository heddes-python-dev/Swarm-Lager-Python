from data import ITEMS
from models import GameState
from sim_core.config import default_model


def preview_rebalance(state: GameState, model: dict | None = None) -> dict | None:
    settings = (default_model() if model is None else model)["slotting"]
    for slot, stack in enumerate(state.stacks):
        if len(stack) < 2:
            continue
        bottom, top = ITEMS[stack[0].sku], ITEMS[stack[-1].sku]
        blockers = len(stack) - 1
        expected = max(0, bottom.demand - top.demand) * (state.seconds / 60)
        benefit = expected * blockers * settings["saved_seconds_per_pick_per_blocker"]
        cost = blockers * (
            settings["move_seconds_per_bin"]
            + settings["energy_wh_per_bin"] * settings["seconds_per_wh"]
        )
        savings = benefit - cost
        if savings > settings["minimum_net_savings_seconds"]:
            return {
                "slot": slot, "blockers": blockers, "net_savings_s": savings,
                "cost_s": cost, "signature": tuple((item.sku, item.qty) for item in stack),
            }
    return None


def apply_rebalance(state: GameState, candidate: dict) -> bool:
    slot = candidate["slot"]
    stack = state.stacks[slot]
    signature = tuple((item.sku, item.qty) for item in stack)
    if len(stack) < 2 or signature != candidate["signature"]:
        return False
    stack.append(stack.pop(0))
    state.relocations += candidate["blockers"]
    state.relocation_roi_seconds += candidate["net_savings_s"]
    state.relocation_cost_seconds += candidate["cost_s"]
    return True
