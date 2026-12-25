from models import Bin, Bot, GameState, Item

ITEMS = {
    "SENSOR": Item("SENSOR", "ESP32 Sensor", 3.0, "#35e0c1", 25, (110, 80, 35), "small"),
    "FILAMENT": Item("FILAMENT", "PETG Filament", 1.2, "#ffc857", 1150, (220, 220, 100), "standard"),
    "PSU": Item("PSU", "24V Netzteil", 0.8, "#7da7ff", 600, (180, 120, 60), "small"),
    "KABEL": Item("KABEL", "USB-C Kabel", 1.8, "#c58cff", 40, (200, 150, 40), "standard"),
}

TASK_LABELS = {
    "PICK": "Kommissionierung",
    "PUTAWAY": "Einlagerung",
    "RECEIVE": "Wareneingang",
    "QC": "Qualitätsprüfung",
    "PACK": "Verpacken",
    "COUNT": "Inventur",
    "DISPATCH": "Versandfreigabe",
}

HUMAN_TASKS = {"RECEIVE", "QC", "PACK", "COUNT", "DISPATCH"}


def new_game_state(system_key: str = "autostore") -> GameState:
    from systems import SYSTEMS

    profile = SYSTEMS[system_key]
    state = GameState(system_key=system_key)
    state.bots = [Bot(f"BOT-{index + 1}") for index in range(profile.bots)]
    for index, (sku, qty) in enumerate((("SENSOR", 8), ("FILAMENT", 4), ("PSU", 8), ("KABEL", 12))):
        state.stacks[index].append(Bin(sku, qty, ITEMS[sku].tote_type))
    return state
