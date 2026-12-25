import unittest

from data import new_game_state
from models import Task
from soll_ist import compare


def build_status_rows(state, core, recommendations=0):
    return [row for row in compare(state, core, recommendations) if row[0] in ("Mensch", "Robotik", "KI")]


class StateWindowTests(unittest.TestCase):
    def test_status_compares_configured_ai_with_open_work(self):
        state = new_game_state()
        state.policy.autonomy = 80
        state.queue.append(Task("T-1", "QC", "PSU", 1, 1, "REF-1"))

        rows = {row[0]: row for row in build_status_rows(state, None)}

        self.assertIn("Automatik", rows["KI"][1])
        self.assertTrue(
            "Prüfen" in rows["KI"][3] or "Abweichung" in rows["KI"][3] or "Zuweisung" in rows["KI"][3]
        )
        human_text = (rows["Mensch"][2] + " " + rows["Mensch"][3]).lower()
        self.assertTrue("wartend" in human_text or "offen" in human_text or "rückstand" in human_text)

    def test_robot_status_reports_bot_bound_backlog_without_ready_bots(self):
        state = new_game_state()
        state.queue.append(Task("T-1", "PICK", "PSU", 1, 1, "REF-1"))
        for bot in state.bots:
            bot.busy = 1

        rows = {row[0]: row for row in build_status_rows(state, None)}

        signal = rows["Robotik"][3].lower()
        self.assertTrue("kein bot" in signal or "bereit" in signal)


if __name__ == "__main__":
    unittest.main()
