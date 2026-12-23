"""S03, S04, S05 (and the inert half of S01): scenario fixtures run through the pure evaluator."""
import io
import json
import math
import subprocess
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
            planned = (step["observation"] or {}).get("calls", 1)
            allowed, _ = monitor.may_read(state, now, planned)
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

    def test_nonexistent_and_ambiguous_times_are_refused_with_the_right_reason(self):
        with self.assertRaisesRegex(ValueError, "does not exist"):
            monitor.resolve_window("Europe/Rome", "2026-03-29", "02:30", "04:00")
        with self.assertRaisesRegex(ValueError, "is ambiguous"):
            monitor.resolve_window("Europe/Rome", "2026-10-25", "02:30", "04:00")

    def test_midnight_end_and_unknown_zone(self):
        self.assertEqual(monitor.resolve_window("Europe/Rome", "2026-12-22", "16:00", "24:00"),
                         ("2026-12-22T15:00:00Z", "2026-12-22T23:00:00Z"))
        self.assertEqual(monitor.resolve_window("Europe/Rome", "2026-10-25", "22:00", "24:00")[1], "2026-10-25T23:00:00Z")
        with self.assertRaisesRegex(ValueError, "unknown or its tz data"):
            monitor.resolve_window("Mars/Olympus", "2026-12-22", "16:00", "17:00")
        with self.assertRaises(ValueError):
            monitor.resolve_window("Europe/Rome", "2026-12-22", "25:00", "26:00")

    def test_window_drives_the_monitor_on_a_dst_day(self):
        start, end = monitor.resolve_window("Europe/Rome", "2026-10-25", "16:00", "17:00")
        state = json.loads((HERE / "fixtures/s05_end_time_exclusive.json").read_text())["state"]
        state.update(start_utc=start, end_exclusive_utc=end)
        state["reference"].pop("trade_date")
        before = monitor.parse_utc("2026-10-25T14:59:59Z")
        self.assertEqual(monitor.may_read(state, before), (False, "before_window"))
        self.assertEqual(monitor.may_read(state, monitor.parse_utc("2026-10-25T15:00:00Z")), (True, "ok"))
        self.assertEqual(monitor.may_read(state, monitor.parse_utc("2026-10-25T16:00:00Z")), (False, "window_ended"))


class ReadGateTest(unittest.TestCase):
    def state(self, **budget):
        doc = json.loads((HERE / "fixtures/s05_budget_calls.json").read_text())["state"]
        doc["budget"].update(budget)
        return doc

    def test_may_read_gates_the_planned_reads(self):
        now = monitor.parse_utc("2026-12-22T15:05:00Z")
        state = self.state(max_calls=3, calls_used=2)
        self.assertEqual(monitor.may_read(state, now, 1), (True, "ok"))
        self.assertEqual(monitor.may_read(state, now, 2), (False, "budget_exhausted"))

    def test_calls_used_never_exceeds_max_calls(self):
        now = monitor.parse_utc("2026-12-22T15:05:00Z")
        state = self.state(max_calls=3, calls_used=2)
        new, alerts = monitor.evaluate(state, {"value": 5001.0, "as_of": "2026-12-22T15:05:00Z", "id": "a", "calls": 2}, now)
        self.assertEqual(new["budget"], state["budget"])
        self.assertEqual([a["code"] for a in alerts], ["read_refused"])

    def test_invalid_calls_is_an_error_not_a_free_read(self):
        now = monitor.parse_utc("2026-12-22T15:05:00Z")
        for bad in (0, -1, True, "2", 1.5):
            with self.assertRaises(ValueError):
                monitor.evaluate(self.state(), {"value": 5001.0, "as_of": "2026-12-22T15:05:00Z", "calls": bad}, now)


class BadValueTest(unittest.TestCase):
    def run_obs(self, **obs):
        state = json.loads((HERE / "fixtures/s05_budget_calls.json").read_text())["state"]
        now = monitor.parse_utc("2026-12-22T15:05:00Z")
        base = {"as_of": "2026-12-22T15:05:00Z", "id": "a", "contract": "ESH7", "trade_date": "2026-12-22"}
        return monitor.evaluate(state, {**base, **obs}, now)

    def test_nan_inf_string_bool_suspend_without_raising(self):
        for value in (float("nan"), math.inf, -math.inf, "5100", True, [5100]):
            new, alerts = self.run_obs(value=value)
            self.assertEqual(new["suspended"], "invalid_value", value)
            self.assertEqual([a["code"] for a in alerts], ["comparison_suspended"])
            self.assertEqual(new["budget"]["calls_used"], 1)
            self.assertEqual(new["last_verified"], {})

    def test_malformed_timestamp_suspends(self):
        new, alerts = self.run_obs(value=5001.0, as_of="yesterday")
        self.assertEqual(new["suspended"], "invalid_as_of")


class ClockSkewTest(unittest.TestCase):
    def evaluate(self, ahead_seconds, value=5001.0):
        state = json.loads((HERE / "fixtures/s05_budget_calls.json").read_text())["state"]
        now = monitor.parse_utc("2026-12-22T15:10:00Z")
        as_of = monitor.fmt_utc(now + monitor.timedelta(seconds=ahead_seconds))
        return monitor.evaluate(state, {"value": value, "as_of": as_of, "id": "a", "contract": "ESH7", "trade_date": "2026-12-22"}, now)

    def test_exactly_60_seconds_ahead_is_accepted_and_clamped(self):
        new, alerts = self.evaluate(60)
        self.assertIsNone(new["suspended"])
        self.assertEqual(new["last_verified"]["as_of"], "2026-12-22T15:10:00Z")
        self.assertEqual(new["last_verified"]["source_as_of"], "2026-12-22T15:11:00Z")
        warning = next(a for a in alerts if a["code"] == "clock_skew")
        self.assertEqual((warning["seconds_ahead"], warning["tolerance_seconds"]), (60, 60))
        self.assertEqual(minischema.validate(new, SCHEMA), [])

    def test_61_seconds_ahead_is_rejected(self):
        new, alerts = self.evaluate(61)
        self.assertEqual(new["suspended"], "future_data")
        self.assertEqual(new["last_verified"], {})
        self.assertEqual([a["code"] for a in alerts], ["comparison_suspended"])

    def test_clock_skew_alerts_only_once_per_monitor(self):
        state = json.loads((HERE / "fixtures/s05_budget_calls.json").read_text())["state"]
        state["budget"]["max_calls"] = 24
        now = monitor.parse_utc("2026-12-22T15:10:00Z")
        codes = []
        for number in range(3):
            moment = now + monitor.timedelta(minutes=number)
            ahead = monitor.fmt_utc(moment + monitor.timedelta(seconds=30))
            state, alerts = monitor.evaluate(state, {"value": 5001.0, "as_of": ahead, "id": f"s{number}",
                                                     "contract": "ESH7", "trade_date": "2026-12-22"}, moment)
            codes.append([a["code"] for a in alerts])
        self.assertEqual(codes, [["clock_skew"], [], []])
        self.assertEqual(state["budget"]["passes_used"], 3)

    def test_on_time_reading_has_no_warning_and_a_skewed_move_still_alerts(self):
        self.assertEqual(self.evaluate(0)[1], [])
        _, alerts = self.evaluate(30, value=5020.0)
        self.assertEqual([a["code"] for a in alerts], ["threshold_crossed", "clock_skew"])


class CliTest(unittest.TestCase):
    SCRIPT = str(SKILL / "scripts/session/monitor.py")

    def run_cli(self, verb, payload, raw=None):
        proc = subprocess.run([sys.executable, "-B", self.SCRIPT, verb], input=raw if raw is not None else json.dumps(payload),
                              capture_output=True, text=True, timeout=30)
        return proc.returncode, json.loads(proc.stdout)

    def test_evaluate_verb_round_trip(self):
        state = json.loads((HERE / "fixtures/s05_budget_calls.json").read_text())["state"]
        code, out = self.run_cli("evaluate", {"state": state, "now": "2026-12-22T15:05:00Z",
            "observation": {"value": 5020.0, "as_of": "2026-12-22T15:05:00Z", "id": "a", "contract": "ESH7", "trade_date": "2026-12-22"}})
        self.assertEqual(code, 0)
        self.assertEqual([a["code"] for a in out["alerts"]], ["threshold_crossed"])
        self.assertEqual(out["state"]["budget"]["calls_used"], 1)
        self.assertEqual(minischema.validate(out["state"], SCHEMA), [])

    def test_other_verbs(self):
        state = json.loads((HERE / "fixtures/s05_budget_calls.json").read_text())["state"]
        code, out = self.run_cli("may-read", {"state": state, "now": "2026-12-22T15:05:00Z", "planned_calls": 4})
        self.assertEqual((code, out), (0, {"allowed": False, "reason": "budget_exhausted"}))
        code, out = self.run_cli("window", {"zone": "Europe/Rome", "date": "2026-12-22", "start": "16:00", "end": "17:00"})
        self.assertEqual((code, out), (0, {"start_utc": "2026-12-22T15:00:00Z", "end_exclusive_utc": "2026-12-22T16:00:00Z"}))
        code, out = self.run_cli("pause", {"state": state})
        self.assertEqual(out["state"]["state"], "paused")
        code, out = self.run_cli("stop", {"state": state})
        self.assertEqual((out["state"]["state"], out["alerts"][0]["code"]), ("stopped", "closed"))

    def test_bad_input_is_a_clean_error_not_a_traceback(self):
        corrupt = json.loads((HERE / "fixtures/s05_budget_calls.json").read_text())["state"]
        corrupt["reference"]["value"] = "abc"
        cases = [("evaluate", {"state": corrupt, "now": "2026-12-22T15:05:00Z", "observation": {
                     "value": 5020.0, "as_of": "2026-12-22T15:05:00Z", "id": "a", "contract": "ESH7", "trade_date": "2026-12-22"}}, None),
                 ("window", {"zone": "Mars/Olympus", "date": "2026-12-22", "start": "16:00", "end": "17:00"}, None),
                 ("window", {"zone": "Europe/Rome", "date": "2026-03-29", "start": "02:30", "end": "04:00"}, None),
                 ("window", {"zone": "Europe/Rome", "date": "2026-12-22", "start": "16:00"}, None),
                 ("evaluate", None, "{not json"), ("evaluate", None, "[1]"), ("evaluate", {"now": "2026-12-22T15:00:00Z"}, None),
                 ("evaluate", {"state": {}, "now": "soon"}, None), ("nosuchverb", {}, None)]
        for verb, payload, raw in cases:
            code, out = self.run_cli(verb, payload, raw)
            self.assertEqual(code, 2, (verb, payload))
            self.assertEqual(out["error"]["code"], "invalid_input")
            self.assertNotIn("Traceback", out["error"]["message"])

    def test_decimal_error_message_names_the_numeric_fields(self):
        corrupt = json.loads((HERE / "fixtures/s05_budget_calls.json").read_text())["state"]
        corrupt["reference"]["value"] = "abc"
        code, out = self.run_cli("evaluate", {"state": corrupt, "now": "2026-12-22T15:05:00Z", "observation": {
            "value": 5020.0, "as_of": "2026-12-22T15:05:00Z", "id": "a", "contract": "ESH7", "trade_date": "2026-12-22"}})
        self.assertEqual(code, 2)
        self.assertIn("numeric field", out["error"]["message"])
        self.assertNotIn("<class", out["error"]["message"])

    def test_unexpected_exceptions_are_not_swallowed(self):
        from unittest import mock
        def boom(data):
            raise RuntimeError("bug")
        with mock.patch.object(monitor, "_verbs", return_value={"evaluate": boom}):
            with self.assertRaises(RuntimeError):
                monitor.main(["evaluate"], io.StringIO("{}"), io.StringIO())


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
