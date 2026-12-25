import json
import math
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def default_model() -> dict:
    path = Path(__file__).resolve().parent.parent / "profiles" / "base.json"
    return load_model(path)


def load_model(path: str | Path) -> dict:
    model = json.loads(Path(path).read_text(encoding="utf-8"))
    validate_model(model)
    return model


def validate_model(model: dict):
    step = model["clock"]["time_step_seconds"]
    if step <= 0 or step > 1 or not math.isclose(round(1 / step) * step, 1):
        raise ValueError("clock.time_step_seconds must divide one second and be no larger than one")
    if model["provenance"]["status"] not in {
        "estimated", "partially_calibrated", "calibrated", "game_value",
    }:
        raise ValueError("provenance.status must identify the model's evidence level")
    for profile in model["motion"].values():
        for key in ("max_speed_mps", "acceleration_mps2", "distance_per_cell_m",
                    "height_per_level_m", "vertical_speed_mps"):
            if not math.isfinite(profile[key]) or profile[key] <= 0:
                raise ValueError(f"motion.{key} must be finite and positive")
    battery = model["battery"]
    if (battery["capacity_wh"] <= 0 or battery["chargers"] < 1
            or not 0 <= battery["reserve_pct"] < battery["cv_start_pct"] < 100
            or battery["max_charge_rate_wh_s"] <= 0 or battery["drive_wh_per_m"] < 0
            or battery["payload_wh_per_m_per_kg"] < 0 or battery["lift_wh_per_m"] < 0):
        raise ValueError("battery capacity, charger count, reserve, or charge curve is invalid")
    if model["reliability"]["mtbf_hours"] <= 0:
        raise ValueError("reliability.mtbf_hours must be positive")
    low, mode, high = model["reliability"]["mttr_seconds"]
    if not 0 < low <= mode <= high:
        raise ValueError("reliability.mttr_seconds must be positive and ordered")
