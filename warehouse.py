from data import ITEMS
from models import Bin, GameState
from sim_core.slotting import apply_rebalance, preview_rebalance
from systems import SYSTEMS


def location_name(index: int, system_key: str = "autostore") -> str:
    if system_key in {"exotec", "hai"}:
        return f"G{index // 4 + 1}-{index % 4 + 1}"
    return f"{chr(65 + index // 4)}-{index % 4 + 1}"


def free_stack(state: GameState, exclude: int = -1, tote_type: str | None = None) -> int:
    profile = SYSTEMS[state.system_key]
    options = [(len(stack), index) for index, stack in enumerate(state.stacks)
               if index != exclude
               and len(stack) < profile.stack_height
               and (not stack or tote_type is None or stack[0].tote_type == tote_type)]
    return min(options)[1] if options else -1


def find_bin(state: GameState, sku: str):
    candidates = []
    for slot, stack in enumerate(state.stacks):
        for level, item_bin in enumerate(stack):
            if item_bin.sku == sku and item_bin.qty > 0:
                candidates.append((len(stack) - 1 - level, slot, level))
    if not candidates:
        return None
    blocking, slot, level = min(candidates)
    return {"slot": slot, "level": level, "blocking": blocking}


def available_locations(state: GameState, sku: str, qty: int = 1) -> list[tuple[str, str]]:
    item = ITEMS[sku]
    profile = SYSTEMS[state.system_key]
    if max(item.dimensions_mm) > profile.item_length_mm or item.weight_g * qty > profile.bin_limit_g:
        return []
    preferred = free_stack(state, tote_type=item.tote_type)
    choices = []
    for index, stack in enumerate(state.stacks):
        same_sku = any(item_bin.sku == sku for item_bin in stack)
        compatible = not stack or stack[0].tote_type == item.tote_type
        existing = next((entry for entry in stack if entry.sku == sku), None)
        weight_ok = item.weight_g * (qty + (existing.qty if existing else 0)) <= profile.bin_limit_g
        if (len(stack) < profile.stack_height and compatible and weight_ok
                and (same_sku or index == preferred)):
            note = "gleicher Artikel" if same_sku else "freier Platz"
            choices.append((str(index), f"{location_name(index, state.system_key)} · {note}"))
    return choices


def store_stock(state: GameState, sku: str, qty: int, slot: int) -> bool:
    item = ITEMS[sku]
    profile = SYSTEMS[state.system_key]
    if (not 0 <= slot < len(state.stacks) or qty < 1
            or item.weight_g * qty > profile.bin_limit_g
            or max(item.dimensions_mm) > profile.item_length_mm):
        return False
    stack = state.stacks[slot]
    compatible = not stack or stack[0].tote_type == item.tote_type
    if len(stack) >= profile.stack_height or not compatible:
        return False
    existing = next((entry for entry in stack if entry.sku == sku), None)
    if existing:
        if item.weight_g * (existing.qty + qty) > profile.bin_limit_g:
            return False
        existing.qty += qty
    else:
        stack.append(Bin(sku, qty, item.tote_type))
    return True


def remove_stock(state: GameState, sku: str, qty: int) -> dict:
    found = find_bin(state, sku)
    if not found:
        return {"ok": False, "taken": 0, "moved": 0}
    stack = state.stacks[found["slot"]]
    moved = 0
    while len(stack) - 1 > found["level"]:
        blocker = stack[-1]
        destination = free_stack(state, found["slot"], blocker.tote_type)
        if destination < 0:
            return {"ok": False, "taken": 0, "moved": moved}
        state.stacks[destination].append(stack.pop())
        moved += 1
    target = stack[found["level"]]
    taken = min(target.qty, qty)
    target.qty -= taken
    if target.qty == 0:
        stack.pop(found["level"])
    return {"ok": True, "taken": taken, "moved": moved, "slot": found["slot"]}


def count_stock(state: GameState, sku: str, slot: int, qty: int) -> bool:
    if not 0 <= slot < len(state.stacks) or qty < 0:
        return False
    item = ITEMS[sku]
    profile = SYSTEMS[state.system_key]
    if item.weight_g * qty > profile.bin_limit_g:
        return False
    stack = state.stacks[slot]
    target = next((entry for entry in stack if entry.sku == sku), None)
    if not target:
        return False
    if qty == 0:
        stack.remove(target)
    else:
        target.qty = qty
    return True


def rebalance(state: GameState, model: dict | None = None) -> int | None:
    candidate = preview_rebalance(state, model)
    if candidate and apply_rebalance(state, candidate):
        return candidate["slot"]
    return None
