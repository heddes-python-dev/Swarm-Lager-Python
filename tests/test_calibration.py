import csv
import tempfile
import unittest
from pathlib import Path

from sim_core.calibration import calibrate
from sim_core.config import default_model, load_model


class CalibrationTests(unittest.TestCase):
    def test_calibration_outputs_provenanced_model_from_csv(self):
        headers = ("activity", "actor", "task_kind", "start_time", "end_time", "system",
                   "distance_m", "energy_wh", "battery_start_pct", "battery_end_pct")
        rows = []
        for index in range(3):
            rows.extend((
                ("service", "human", "PICK", 0, 10 + index, "", "", "", "", ""),
                ("travel", "robot", "", 0, 10, "autostore", 10, "", "", ""),
                ("energy", "", "", 0, 1, "", 5, 10, "", ""),
                ("repair", "robot", "", 0, 10, "", "", "", "", ""),
                ("charging", "robot", "", 0, 10, "", "", "", 0, 10),
            ))
        with tempfile.TemporaryDirectory() as directory:
            source, target = Path(directory) / "logs.csv", Path(directory) / "model.json"
            with source.open("w", newline="", encoding="utf-8") as file:
                writer = csv.writer(file)
                writer.writerow(headers)
                writer.writerows(rows)
            fitted = calibrate(source, target, default_model())
            model = load_model(target)
        self.assertIn("service_seconds.human.PICK", fitted)
        self.assertEqual(model["provenance"]["status"], "partially_calibrated")
        self.assertEqual(model["battery"]["drive_wh_per_m"], 2)


if __name__ == "__main__":
    unittest.main()
