"""Tests for the alert rules. Run with: python3 -m unittest discover -s tests -v"""

import importlib.util
import os
import sys
import unittest

# Load alerts.py directly: importing the package would import Home Assistant.
_PATH = os.path.join(
    os.path.dirname(__file__), "..", "custom_components", "madoka_alerts", "alerts.py"
)
_spec = importlib.util.spec_from_file_location("alerts", _PATH)
alerts = importlib.util.module_from_spec(_spec)
sys.modules["alerts"] = alerts  # dataclasses looks the module up by name
_spec.loader.exec_module(alerts)

CLEAR = {"filter": False, "error": False, "warning": False, "alarm": False}


class CompareTests(unittest.TestCase):
    def test_active_at_startup_is_announced_once(self):
        events = alerts.compute_events({}, {**CLEAR, "filter": True})
        self.assertEqual([e.key for e in events], ["filter"])
        self.assertTrue(events[0].active)

    def test_steady_condition_is_not_repeated(self):
        previous = {**CLEAR, "filter": True}
        self.assertEqual(alerts.compute_events(previous, {**CLEAR, "filter": True}), [])

    def test_rising_edge_is_announced(self):
        events = alerts.compute_events(CLEAR, {**CLEAR, "error": True}, error_code="U4-01")
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].key, "error")
        self.assertIn("U4-01", events[0].message)

    def test_none_is_never_an_all_clear_nor_an_alert(self):
        previous = {**CLEAR, "filter": True}
        current = {"filter": None, "error": None, "warning": None, "alarm": None}
        self.assertEqual(alerts.compute_events(previous, current, notify_on_resolved=True), [])

    def test_none_keeps_last_known_value(self):
        known = alerts.merge_known({**CLEAR, "filter": True}, {"filter": None, "error": False})
        self.assertTrue(known["filter"])
        self.assertFalse(known["error"])

    def test_resolved_only_when_asked(self):
        previous = {**CLEAR, "filter": True}
        self.assertEqual(alerts.compute_events(previous, CLEAR), [])
        events = alerts.compute_events(previous, CLEAR, notify_on_resolved=True)
        self.assertEqual(len(events), 1)
        self.assertFalse(events[0].active)

    def test_error_text_without_code(self):
        self.assertEqual(alerts.describe("error"), "The unit reports an error.")


class UnreachableTests(unittest.TestCase):
    def test_announced_once_after_threshold(self):
        self.assertIsNone(alerts.unreachable_event(9, 10, False))
        event = alerts.unreachable_event(10, 10, False)
        self.assertIsNotNone(event)
        self.assertTrue(event.active)
        self.assertIsNone(alerts.unreachable_event(50, 10, True))

    def test_recovery_only_after_an_announced_outage(self):
        self.assertIsNone(alerts.recovered_event(False))
        event = alerts.recovered_event(True)
        self.assertFalse(event.active)


if __name__ == "__main__":
    unittest.main()
