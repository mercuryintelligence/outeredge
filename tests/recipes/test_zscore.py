import json
import statistics
import unittest

from recipe_loader import CONTRACT_KEYS, load, missing_path, run_args, run_cli

recipe = load("zscore")

# 10-year Treasury par yield in percent, 2026. Source: US Department of the Treasury, Daily Treasury Par Yield
# Curve Rates (home.treasury.gov, public domain, read 2026-12-26). Real holidays: 11 and 26 November.
YIELDS = [
    ("11-09", "4.88"), ("11-10", "4.98"), ("11-12", "5.10"), ("11-13", "5.15"), ("11-16", "5.12"),
    ("11-17", "5.10"), ("11-18", "5.07"), ("11-19", "5.04"), ("11-20", "4.92"), ("11-23", "4.92"),
    ("11-24", "4.91"), ("11-25", "4.85"), ("11-27", "4.94"), ("11-30", "4.93"), ("12-01", "5.06"),
    ("12-02", "5.07"), ("12-03", "5.08"), ("12-04", "5.01"), ("12-07", "5.01"), ("12-08", "5.01"),
    ("12-09", "4.92"), ("12-10", "4.93"), ("12-11", "4.88"), ("12-14", "4.86"), ("12-15", "4.84"),
    ("12-16", "4.90"), ("12-17", "4.99"), ("12-18", "4.98"), ("12-21", "5.02"), ("12-22", "5.02"),
    ("12-23", "5.03"), ("12-24", "5.04"),
]
CLOSED = ["2026-11-11", "2026-11-26"]
AS_OF = "2026-12-25T00:30:00Z"


def yields():
    return [{"trade_date": "2026-" + day, "close": close} for day, close in YIELDS]


def bar(stamp, close, contract="ESH27", generation=5, **extra):
    """A daily bar in the form of query_candles, invented prices."""
    return dict({"timestamp": stamp, "trade_date": None, "close": close, "source_contract": contract,
                 "factor_generation": generation}, **extra)


def week(closes=("10", "11", "12", "13", "14"), **kw):
    """Trade dates 7 to 11 December 2026 (winter, bars start at 23:00 UTC on the evening before)."""
    return [bar("2026-12-%02dT23:00:00Z" % (6 + n), close, **kw) for n, close in enumerate(closes)]


WEEK_AS_OF = "2026-12-11T22:30:00Z"
WEEK_DAYS = ["2026-12-%02d" % day for day in range(7, 12)]


class ZscoreTest(unittest.TestCase):
    def score(self, rows, window=5, as_of=WEEK_AS_OF, closed=()):
        return recipe.compute(rows, window, as_of, list(closed))

    def test_public_treasury_yields_match_an_independent_calculation(self):
        out = recipe.compute(yields(), 20, AS_OF, CLOSED)
        closes = [float(close) for _, close in YIELDS[-20:]]
        expected = (closes[-1] - statistics.mean(closes)) / statistics.stdev(closes)
        self.assertEqual(out["result"]["status"], "ok")
        self.assertEqual(out["result"]["date"], "2026-12-24")
        self.assertAlmostEqual(float(out["result"]["z"]), expected, places=4)
        self.assertEqual(len(out["result"]["series"]), len(YIELDS) - 19)
        self.assertEqual(recipe.exit_code(out), 0)
        self.assertEqual(set(out), CONTRACT_KEYS)
        json.dumps(out)

    def test_sample_deviation_and_a_straight_trend(self):
        result = self.score(week())["result"]
        self.assertEqual((result["mean"], result["stdev"]), ("12", "1.58113883"))  # n - 1, not n
        self.assertEqual(result["z"], "1.2649")
        self.assertEqual(self.score(week(("14", "13", "12", "11", "10")))["result"]["z"], "-1.2649")

    def test_a_missing_day_refuses_the_window_and_is_named(self):
        rows = yields()
        del rows[-7]
        gone = "2026-" + YIELDS[-7][0]
        out = recipe.compute(rows, 20, AS_OF, CLOSED)
        self.assertEqual((out["result"]["status"], out["result"]["reason"]), ("not available", "gap_in_window"))
        self.assertEqual(out["result"]["missing_dates"], [gone])
        self.assertNotIn("z", out["result"])
        self.assertEqual(recipe.exit_code(out), 4)

    def test_a_holiday_that_is_not_named_counts_as_missing(self):
        out = recipe.compute(yields(), 21, AS_OF, [])
        self.assertEqual(out["result"]["missing_dates"], ["2026-11-26"])

    def test_the_bar_of_a_holiday_session_belongs_to_the_next_trade_date(self):
        # Thanksgiving: one session from Wednesday evening to Friday, trade date Friday 27 November.
        stamps = ["2026-11-22", "2026-11-23", "2026-11-24", "2026-11-25", "2026-11-29"]
        rows = [bar(day + "T23:00:00Z", str(10 + n)) for n, day in enumerate(stamps)]
        out = self.score(rows, as_of="2026-11-30T22:30:00Z", closed=["2026-11-26"])
        self.assertEqual(out["result"]["status"], "ok")
        self.assertIn("2026-11-27", out["included"])
        early = self.score(rows[:4], as_of="2026-11-27T10:00:00Z", closed=["2026-11-26"])
        self.assertEqual(early["excluded"], [{"index": 3, "reason": "bar_not_complete", "date": "2026-11-27"}])
        stray = self.score(rows + [bar("2026-11-26T23:00:00Z", "99")], as_of="2026-11-30T22:30:00Z", closed=["2026-11-26"])
        self.assertEqual(stray["excluded"], [{"index": 3, "reason": "bar_on_closed_date", "date": "2026-11-26"}])
        self.assertEqual(stray["result"]["status"], "not available")

    def test_a_wrong_closed_date_gives_no_value(self):
        inside = self.score(week(), closed=[WEEK_DAYS[2]])
        self.assertEqual((inside["result"]["status"], "z" in inside["result"]), ("not available", False))
        served = [dict(row, trade_date=day) for row, day in zip(week(), WEEK_DAYS)]
        last = self.score(served, closed=[WEEK_DAYS[-1]], window=5)
        self.assertEqual(last["excluded"][0]["reason"], "bar_on_closed_date")
        self.assertNotIn("z", last["result"])
        # an early close named as closed, read on Monday before the build of its bar: two named days in a row
        rows = [bar("2026-12-%02dT23:00:00Z" % d, "10%d" % i) for i, d in enumerate((16, 17, 20, 21, 22, 23))]
        moved = self.score(rows, as_of="2026-12-28T22:30:00Z", closed=["2026-12-24", "2026-12-25"])
        self.assertEqual(moved["result"]["reason"], "bar_on_closed_date")
        self.assertEqual(moved["result"]["last_window"]["date"], "2026-12-23")

    def test_a_moved_bar_is_named_in_a_warning(self):
        # the last date named as closed by mistake: its bar looks like a joined session, so the answer says it
        out = self.score(week(), as_of="2026-12-14T23:30:00Z", closed=[WEEK_DAYS[-1]])
        self.assertIn("2026-12-11 counts for 2026-12-14", " ".join(out["warnings"]))
        self.assertEqual(self.score(week())["warnings"], [])

    def test_stored_spread_rows_as_returned_and_a_stale_leg(self):
        rows = [{"spread_id": "SR3H27-M27", "asof_ts": row["timestamp"], "spread_price": row["close"], "status": None,
                 "stale": None, "complete": True, "quality": "leg_stale",
                 "legs": [{"contract": "SR3H27", "stale": False}, {"contract": "SR3M27", "stale": False}]} for row in week()]
        self.assertEqual(self.score(rows)["result"]["z"], "1.2649")
        for change in ({"legs": [{"contract": "SR3M27", "stale": True}]}, {"stale": True}, {"status": "stale"}, {"legs": []}):
            out = self.score(rows[:2] + [dict(rows[2], **change)] + rows[3:])
            self.assertEqual(out["excluded"][0]["reason"], "stale_price")
            self.assertNotIn("z", out["result"])

    def test_a_value_with_a_bad_row_beside_it_is_partial_evidence(self):
        older = bar("2026-12-03T23:00:00Z", "2e12")
        out = self.score([older] + week())
        self.assertEqual((out["result"]["status"], out["excluded"][0]["reason"]), ("ok", "invalid_price"))
        self.assertEqual(recipe.exit_code(out), 4)

    def test_trade_date_in_winter_summer_and_on_eurex(self):
        for stamp, day in (("2026-12-23T23:00:00Z", "2026-12-24"), ("2026-07-22T22:00:00Z", "2026-07-23"),
                           ("2026-12-23T00:10:00Z", "2026-12-23"), ("2026-07-22T23:10:00Z", "2026-07-23")):
            self.assertEqual(recipe._row_day(bar(stamp, "1")).isoformat(), day)

    def test_the_forming_bar_never_enters(self):
        rows = week() + [bar("2026-12-13T23:00:00Z", "99")]
        out = self.score(rows, as_of="2026-12-14T15:00:00Z")
        self.assertEqual(out["result"]["date"], "2026-12-11")
        self.assertEqual(out["excluded"], [{"index": 5, "reason": "bar_not_complete", "date": "2026-12-14"}])
        self.assertEqual(recipe.exit_code(out), 0)
        self.assertEqual(self.score(week()[:4] + [dict(week()[4], complete=False)])["excluded"][0]["reason"],
                         "bar_not_complete")

    def test_an_old_series_is_not_shown_as_current(self):
        out = self.score(week(), as_of="2026-12-16T12:00:00Z")
        self.assertEqual(out["result"]["reason"], "newest_bar_missing")
        self.assertEqual(out["result"]["missing_dates"], ["2026-12-14", "2026-12-15"])
        self.assertEqual(out["result"]["last_window"]["z"], "1.2649")
        just_closed = self.score(week(), as_of="2026-12-14T23:30:00Z")
        self.assertEqual(just_closed["result"]["status"], "ok")
        self.assertIn("no usable bar for 2026-12-14", just_closed["warnings"][0])

    def test_rolls_and_builds_are_not_mixed(self):
        rows = week()
        rows[0]["source_contract"] = "ESZ26"
        self.assertEqual(self.score(rows)["result"]["status"], "ok")  # one adjusted build
        rows[0]["factor_generation"] = 4
        self.assertEqual(self.score(rows)["result"]["reason"], "mixed_generation")
        raw = week(generation=None)
        self.assertEqual(self.score(raw)["result"]["status"], "ok")  # one contract, raw prices
        raw[0]["source_contract"] = "ESZ26"
        self.assertEqual(self.score(raw)["result"]["reason"], "roll_not_adjusted")

    def test_a_treasury_spread_over_a_roll_gives_no_value(self):
        rows = [{"spread_id": "TUT", "front_symbol": "ZTZ26", "back_symbol": "ZNZ26", "asof_ts": row["timestamp"],
                 "spread_price": row["close"], "complete": True} for row in week()]
        self.assertEqual(self.score(rows)["result"]["z"], "1.2649")
        rows[3:] = [dict(row, front_symbol="ZTH27", back_symbol="ZNH27") for row in rows[3:]]
        out = self.score(rows)
        self.assertEqual(out["result"]["reason"], "roll_not_adjusted")
        self.assertNotIn("z", out["result"])

    def test_spreads_can_be_negative_or_zero(self):
        out = self.score([{"timestamp": "2026-12-%02dT23:00:00Z" % (6 + n), "close": c, "complete": True}
                          for n, c in enumerate((-0.02, -0.01, 0, 0.01, 0.02))])
        self.assertEqual(out["result"]["z"], "1.2649")

    def test_no_value_without_variance_or_history(self):
        self.assertEqual(self.score(week(("5",) * 5))["result"]["reason"], "zero_variance")
        self.assertEqual(self.score(week()[:4])["result"]["reason"], "insufficient_history")
        self.assertEqual(self.score([])["result"]["reason"], "insufficient_history")

    def test_bad_rows_are_excluded_with_a_reason(self):
        good = week()
        cases = {"malformed_row": 7, "invalid_date": bar("2026-12-07 23:00", "1"), "invalid_price": bar("2026-12-09T23:00:00Z", "NaN"),
                 "weekend_date": bar("2026-12-04T23:00:00Z", "1"), "conflicting_duplicate": bar("2026-12-06T23:00:00Z", "77")}
        for reason, row in cases.items():
            reasons = {item["reason"] for item in self.score(good + [row])["excluded"]}
            self.assertEqual(reasons, {reason})
        self.assertEqual(self.score(good + good[:1])["result"]["z"], "1.2649")  # identical duplicate

    def test_reading_does_not_promise_a_return(self):
        reading = self.score(week())["result"]["reading"]
        self.assertIn("about 10 of 100 days", reading)
        self.assertIn("does not say that the price will return", reading)

    def test_cli(self):
        payload = {"window": 5, "as_of": WEEK_AS_OF, "closed_dates": [], "rows": week()}
        done = run_cli("zscore", payload)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        self.assertEqual(json.loads(done.stdout)["result"]["z"], "1.2649")
        for bad in ({"rows": week()}, week(), dict(payload, window=2), dict(payload, closed_dates="2026-12-25"),
                    dict(payload, rows=None), dict(payload, as_of="yesterday")):
            done = run_cli("zscore", bad)
            self.assertEqual((done.returncode, done.stdout), (2, ""))
            self.assertTrue(done.stderr.startswith("error: invalid input"))
        self.assertEqual(run_cli("zscore", raw="{").returncode, 2)
        self.assertEqual(run_args("zscore", ["--offline", "--input", missing_path()]).returncode, 2)
        self.assertEqual(run_args("zscore", ["--input", missing_path()]).returncode, 2)


if __name__ == "__main__":
    unittest.main()
