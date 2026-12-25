import csv
import json
import math
from datetime import datetime
from pathlib import Path
from statistics import median

from systems import SYSTEMS

REQUIRED_COLUMNS = {
    "activity", "actor", "task_kind", "start_time", "end_time", "system",
    "distance_m", "energy_wh", "battery_start_pct", "battery_end_pct",
}


def calibrate(input_path, output_path, base_model):
    source_path, target_path = Path(input_path).resolve(), Path(output_path).resolve()
    if source_path == target_path:
        raise ValueError("Calibration output must not overwrite the input CSV")
    if target_path.exists():
        raise FileExistsError(f"Calibration output already exists: {target_path}")
    observations, speeds, energy_rates, repairs, charges = _read_observations(input_path, base_model)
    model = json.loads(json.dumps(base_model))
    fitted = {}
    for (actor, task), values in observations.items():
        model["service_seconds"][actor][task] = _quantiles(values)
        fitted[f"service_seconds.{actor}.{task}"] = len(values)
    for architecture, values in speeds.items():
        model["motion"][architecture]["max_speed_mps"] = round(median(values), 4)
        fitted[f"motion.{architecture}.max_speed_mps"] = len(values)
    if len(energy_rates) >= 3:
        model["battery"]["drive_wh_per_m"] = round(median(energy_rates), 4)
        fitted["battery.drive_wh_per_m"] = len(energy_rates)
    if len(repairs) >= 3:
        model["reliability"]["mttr_seconds"] = _quantiles(repairs)
        fitted["reliability.mttr_seconds"] = len(repairs)
    if len(charges) >= 3:
        model["battery"]["max_charge_rate_wh_s"] = round(median(charges), 4)
        fitted["battery.max_charge_rate_wh_s"] = len(charges)
    if not fitted:
        raise ValueError("No usable calibration observations were found")
    model["provenance"] = {
        "status": "partially_calibrated",
        "description": "Messdaten angepasst; nicht beobachtete Werte bleiben geschätzt.",
        "source_file": Path(input_path).name,
        "calibrated_parameters": fitted,
        "acceleration_and_energy": "estimated unless separately measured",
    }
    target_path.parent.mkdir(parents=True, exist_ok=True)
    target_path.write_text(json.dumps(model, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return fitted


def _read_observations(input_path, base_model):
    observations, speeds = {}, {"grid": [], "rack_climber": []}
    energy_rates, repairs, charges = [], [], []
    with Path(input_path).open(newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        missing = REQUIRED_COLUMNS - set(reader.fieldnames or ())
        if missing:
            raise ValueError(f"Calibration CSV lacks columns: {', '.join(sorted(missing))}")
        for line_number, row in enumerate(reader, 2):
            duration = _timestamp(row["end_time"]) - _timestamp(row["start_time"])
            if not math.isfinite(duration) or duration <= 0:
                raise ValueError(f"Invalid duration on CSV line {line_number}")
            activity = row["activity"].strip().lower()
            if activity == "service":
                actor, task = row["actor"].strip().lower(), row["task_kind"].strip().upper()
                if task not in base_model["service_seconds"].get(actor, {}):
                    raise ValueError(f"Unsupported actor/task on CSV line {line_number}")
                observations.setdefault((actor, task), []).append(duration)
            elif activity == "travel":
                system = row["system"].strip().lower()
                if system not in SYSTEMS:
                    raise ValueError(f"Unknown system on CSV line {line_number}: {system}")
                distance = float(row["distance_m"])
                if not math.isfinite(distance) or distance <= 0:
                    raise ValueError(f"Invalid distance on CSV line {line_number}")
                architecture = "grid" if "Grid" in SYSTEMS[system].architecture else "rack_climber"
                speeds[architecture].append(distance / duration)
            elif activity == "energy":
                energy = float(row["energy_wh"])
                distance = float(row["distance_m"])
                if not math.isfinite(energy) or energy <= 0 or not math.isfinite(distance) or distance <= 0:
                    raise ValueError(f"Invalid energy observation on CSV line {line_number}")
                energy_rates.append(energy / distance)
            elif activity == "repair":
                repairs.append(duration)
            elif activity == "charging":
                start = float(row["battery_start_pct"])
                end = float(row["battery_end_pct"])
                delta_wh = (end - start) * base_model["battery"]["capacity_wh"] / 100
                if not 0 <= start < end <= 100:
                    raise ValueError(f"Invalid battery percentages on CSV line {line_number}")
                charges.append(delta_wh / duration)
            else:
                raise ValueError(f"Unsupported activity on CSV line {line_number}: {activity}")
    return (
        {key: values for key, values in observations.items() if len(values) >= 3},
        {key: values for key, values in speeds.items() if len(values) >= 3},
        energy_rates, repairs, charges,
    )


def _timestamp(value):
    try:
        return float(value)
    except ValueError:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()


def _quantiles(values):
    ordered = sorted(values)
    return [round(_quantile(ordered, q), 3) for q in (0.05, 0.5, 0.95)]


def _quantile(values, probability):
    index = (len(values) - 1) * probability
    lower = int(index)
    upper = min(lower + 1, len(values) - 1)
    return values[lower] + (values[upper] - values[lower]) * (index - lower)
