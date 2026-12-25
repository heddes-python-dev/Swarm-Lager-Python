import argparse
import json
from pathlib import Path

from sim_core.calibration import calibrate
from sim_core.config import default_model, load_model


def main():
    parser = argparse.ArgumentParser(description="Calibrate estimated model values from warehouse CSV observations")
    parser.add_argument("--input", required=True, help="CSV with operation timestamps and optional travel distances")
    parser.add_argument("--output", required=True, help="New JSON model path; source model is never overwritten")
    parser.add_argument("--base-model", help="Optional JSON model to calibrate on top of")
    args = parser.parse_args()
    base_path = Path(args.base_model).resolve() if args.base_model else (
        Path(__file__).resolve().parent / "profiles" / "base.json"
    )
    if Path(args.output).resolve() == base_path:
        raise SystemExit("Output must differ from the base model path")
    base = load_model(args.base_model) if args.base_model else default_model()
    fitted = calibrate(args.input, args.output, base)
    print(json.dumps({"output": args.output, "calibrated_parameters": fitted}, indent=2))


if __name__ == "__main__":
    main()
