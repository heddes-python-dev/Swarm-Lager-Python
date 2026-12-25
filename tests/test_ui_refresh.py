import unittest
from unittest.mock import patch

from data import new_game_state
from simulation import ShiftRunner


class FakeRoot:
    def __init__(self):
        self.callbacks = []

    def after(self, delay, callback):
        self.callbacks.append((delay, callback))
        return len(self.callbacks)

    def after_cancel(self, _):
        pass


class UiRefreshTests(unittest.TestCase):
    def test_runner_skips_redundant_refreshes_between_simulation_seconds(self):
        root = FakeRoot()
        updates = []
        runner = ShiftRunner(root, lambda: updates.append(runner.core.elapsed_s), lambda: None)
        state = new_game_state()
        state.policy.shift_minutes = 1

        with patch("simulation.time.monotonic", side_effect=(10.0, 10.5, 11.0)):
            runner.start(state)
            runner._tick()
            self.assertEqual(updates, [])
            runner._tick()

        self.assertEqual(updates, [1])
        self.assertEqual([delay for delay, _ in root.callbacks], [200, 200, 200])
        runner.stop()


if __name__ == "__main__":
    unittest.main()
