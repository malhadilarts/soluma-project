import json
import tempfile
import time
import unittest
from pathlib import Path

from soluma.sensor import (
    CONTEXT_KEYS,
    ActivityMonitor,
    pause_message,
    read_context,
)


class SensorTests(unittest.TestCase):
    def make_monitor(self, path):
        monitor = ActivityMonitor(path, enable_pynput=False)
        self.assertEqual(monitor.activity_source, "none")
        return monitor

    def test_labels_only_and_no_goal_leak(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sensor_context.json"
            monitor = self.make_monitor(path)
            monitor.note_activity()
            data = monitor.tick()
            self.assertEqual(set(data), set(CONTEXT_KEYS))
            raw = path.read_text(encoding="utf-8")
            self.assertNotIn("autonomous", raw)
            for value in data.values():
                self.assertNotIsInstance(value, (dict, list, bytes))

    def test_thresholds_and_distinct_messages(self):
        soft = pause_message("suggest_pause", 55)
        firm = pause_message("pause_needed", 65)
        self.assertIsNone(pause_message("none", 10))
        self.assertIn("?", soft)
        self.assertNotEqual(soft, firm)
        self.assertIn("recommend", firm)

    def test_hint_changes_with_elapsed_time(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sensor_context.json"
            monitor = self.make_monitor(path)
            monitor.minutes = 49.5
            monitor.last_tick = time.monotonic() - 60
            monitor.last_activity = time.monotonic()
            data = monitor.tick()
            self.assertEqual(data["pause_hint"], "suggest_pause")
            self.assertAlmostEqual(data["deep_work_minutes"], 50.5, places=1)

            monitor.last_tick = time.monotonic() - 600
            data = monitor.tick()
            self.assertEqual(data["pause_hint"], "pause_needed")

    def test_human_answer_suppresses_prompt(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sensor_context.json"
            monitor = self.make_monitor(path)
            monitor.snooze(5)
            monitor.minutes = 70
            self.assertEqual(monitor.tick()["pause_hint"], "none")
            monitor.reset()
            self.assertEqual(monitor.minutes, 0.0)
            self.assertEqual(monitor.hint, "none")

    def test_read_context_whitelists_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sensor_context.json"
            path.write_text(json.dumps({"pause_hint": "none", "autonomous_research_goal": "x"}), encoding="utf-8")
            self.assertNotIn("autonomous_research_goal", read_context(path))
            self.assertEqual(read_context(path)["pause_hint"], "none")


if __name__ == "__main__":
    unittest.main()
