import unittest

from data import new_game_state
from systems import SYSTEMS
from warehouse_scene import _draw_bots


class RecordingCanvas:
    def __init__(self):
        self.calls = []

    def __getattr__(self, name):
        if name.startswith("create_"):
            return lambda *args, **kwargs: self.calls.append((name, args, kwargs))
        raise AttributeError(name)


class WarehouseSceneTests(unittest.TestCase):
    def test_bot_on_port_route_renders_at_a_port(self):
        state = new_game_state()
        bot = state.bots[0]
        bot.busy = 1
        bot.route_lane = "Port"
        state.bots = [bot]
        canvas = RecordingCanvas()

        _draw_bots(canvas, state, 800, 600, 400, 68, 25, 12.5, 15)

        bot_shapes = [args for name, args, options in canvas.calls
                      if name == "create_polygon" and options.get("fill") == "#35e0c1"]
        self.assertEqual(len(bot_shapes), 1)
        ports = SYSTEMS[state.system_key].ports
        expected_x = 400 + (0 % ports - (ports - 1) / 2) * 110
        self.assertAlmostEqual(bot_shapes[0][2], expected_x)


if __name__ == "__main__":
    unittest.main()
