"""S03, S04, S05 (and the inert half of S01): scenario fixtures run through the pure evaluator."""
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parents[1] / "plugins/outeredge/skills/outeredge"
sys.path.insert(0, str(SKILL / "scripts/session"))
sys.path.insert(0, str(HERE))
import monitor  # noqa: E402
import minischema  # noqa: E402

SCHEMA = json.loads((SKILL / "schemas/monitoring.v1.json").read_text())
FIXTURES = sorted((HERE / "fixtures").glob("s0*.json"))


def check_schema(case, state, label):
    errors = minischema.validate(state, SCHEMA)
    case.assertEqual(errors, [], f"{label}: {errors}")


def run_scenario(case, doc):
    state = doc["state"]
    check_schema(case, state, "initial state")
    for number, step in enumerate(doc["steps"], 1):
        now = monitor.parse_utc(step["now"])
        before = json.dumps(state, sort_keys=True)
        action = step.get("action")
        if action == "activate":
            state, alerts = monitor.activate(state, now)
        elif action == "pause":
            state, alerts = monitor.pause(state), []
        elif action == "resume":
            state, alerts = monitor.resume(state, now)
        elif action == "stop":
            state, alerts = monitor.stop(state)
        else:
            allowed, _ = monitor.may_read(state, now)
            new, alerts = monitor.evaluate(state, step["observation"], now)
            case.assertEqual(json.dumps(state, sort_keys=True), before, "evaluate must not mutate its input")
            if "may_read" in step["expect"]:
                case.assertEqual(allowed, step["expect"]["may_read"], f"step {number} may_read")
            state = new
        check_schema(case, state, f"step {number}")
        expect = step["expect"]
        label = f"step {number}"
        case.assertEqual([a["code"] for a in alerts], expect.get("alerts", []), f"{label} alerts {alerts}")
        for key in ("state", "suspended", "closed_reason", "last_notification_utc", "next_eligible_utc"):
            if key in expect:
                case.assertEqual(state.get(key), expect[key], f"{label} {key}")
        for key in ("passes_used", "calls_used"):
            if key in expect:
                case.assertEqual(state["budget"][key], expect[key], f"{label} {key}")
        if "last_verified_as_of" in expect:
            case.assertEqual(state["last_verified"].get("as_of"), expect["last_verified_as_of"], f"{label} checkpoint")
        if expect.get("alert_after_gap"):
            case.assertTrue(alerts[0].get("after_gap"), f"{label} after_gap")
    return state


class ScenarioTest(unittest.TestCase):
    def test_every_scenario_fixture(self):
        self.assertGreaterEqual(len(FIXTURES), 10)
        for path in FIXTURES:
            with self.subTest(path.name):
                run_scenario(self, json.loads(path.read_text()))

    def test_fixture_names_cover_s01_to_s05(self):
        names = " ".join(p.name for p in FIXTURES)
        for tag in ("s01", "s03", "s04", "s05"):
            self.assertIn(tag, names)


class ThresholdTest(unittest.TestCase):
    def test_boundary_is_exact_not_float_luck(self):
        self.assertTrue(monitor.move_reaches(5020, 5000, 0.004))
        self.assertTrue(monitor.move_reaches(4980, 5000, 0.004))
        self.assertFalse(monitor.move_reaches(5019.99, 5000, 0.004))
        self.assertTrue(monitor.move_reaches(1.1, 1.0, 0.1))  # 0.1 move, float 1.1-1.0 is 0.10000000000000009


class WindowTest(unittest.TestCase):
    def test_winter_window_matches_spec_example(self):
        self.assertEqual(monitor.resolve_window("Europe/Rome", "2026-12-22", "16:00", "17:00"),
                         ("2026-12-22T15:00:00Z", "2026-12-22T16:00:00Z"))

    def test_summer_window_uses_cest(self):
        self.assertEqual(monitor.resolve_window("Europe/Rome", "2026-10-24", "16:00", "17:00"),
                         ("2026-10-24T14:00:00Z", "2026-10-24T15:00:00Z"))

    def test_fall_back_day_window_is_four_real_hours(self):
        start, end = monitor.resolve_window("Europe/Rome", "2026-10-25", "01:00", "04:00")
        self.assertEqual((start, end), ("2026-10-24T23:00:00Z", "2026-10-25T03:00:00Z"))

    def test_after_fall_back_uses_cet(self):
        self.assertEqual(monitor.resolve_window("Europe/Rome", "2026-10-25", "16:00", "17:00")[0], "2026-10-25T15:00:00Z")

    def test_spring_forward_day(self):
        self.assertEqual(monitor.resolve_window("Europe/Rome", "2026-03-29", "16:00", "17:00")[0], "2026-03-29T14:00:00Z")
        start, end = monitor.resolve_window("Europe/Rome", "2026-03-29", "01:00", "04:00")
        self.assertEqual((start, end), ("2026-03-29T00:00:00Z", "2026-03-29T02:00:00Z"))

    def test_nonexistent_and_ambiguous_times_are_refused(self):
        with self.assertRaises(ValueError):
            monitor.resolve_window("Europe/Rome", "2026-03-29", "02:30", "04:00")
        with self.assertRaises(ValueError):
            monitor.resolve_window("Europe/Rome", "2026-10-25", "02:30", "04:00")

    def test_window_drives_the_monitor_on_a_dst_day(self):
        start, end = monitor.resolve_window("Europe/Rome", "2026-10-25", "16:00", "17:00")
        state = json.loads((HERE / "fixtures/s05_end_time_exclusive.json").read_text())["state"]
        state.update(start_utc=start, end_exclusive_utc=end)
        state["reference"].pop("trade_date")
        before = monitor.parse_utc("2026-10-25T14:59:59Z")
        self.assertEqual(monitor.may_read(state, before), (False, "before_window"))
        self.assertEqual(monitor.may_read(state, monitor.parse_utc("2026-10-25T15:00:00Z")), (True, "ok"))
        self.assertEqual(monitor.may_read(state, monitor.parse_utc("2026-10-25T16:00:00Z")), (False, "window_ended"))


class SpecExampleTest(unittest.TestCase):
    def test_spec_example_state_validates_and_stays_inert_until_active(self):
        state = json.loads((HERE / "fixtures/spec_example_monitoring.json").read_text())
        check_schema(self, state, "spec example")
        new, alerts = monitor.evaluate(state, {"value": 5100.0, "as_of": "2026-12-22T15:05:00Z", "id": "x"},
                                       monitor.parse_utc("2026-12-22T15:05:00Z"))
        self.assertEqual((new["state"], alerts), ("proposed", []))

    def test_bad_state_fails_the_schema(self):
        state = json.loads((HERE / "fixtures/spec_example_monitoring.json").read_text())
        state["state"] = "running"
        state["trigger"]["absolute_return_fraction"] = 0
        self.assertEqual(len(minischema.validate(state, SCHEMA)), 2)


if __name__ == "__main__":
    unittest.main()
