import json
import random
import statistics
import unittest

from recipe_loader import CONTRACT_KEYS, load, missing_path, run_args, run_cli

recipe = load("move-adr")

# Invented numbers in the form of a daily_stats block of query_volatility detail.
ROW = {"symbol": "ESc1", "session_scope": "full_day", "trade_date": "2026-12-24", "complete": True,
       "ret_1d_ticks": 100, "ret_5d_ticks": -700, "ret_20d_ticks": 900, "adr_ticks": 400}


class MoveAdrTest(unittest.TestCase):
    def moves(self, **kw):
        return recipe.compute([dict(ROW, **kw)])["result"]["items"][0]["moves"]

    def test_ratio_and_sign(self):
        out = recipe.compute([ROW])
        moves = out["result"]["items"][0]["moves"]
        self.assertEqual([moves[h]["move_in_adr"] for h in ("1d", "5d", "20d")], ["0.25", "-1.75", "2.25"])
        self.assertEqual(set(out), CONTRACT_KEYS)
        self.assertEqual(recipe.exit_code(out), 0)
        self.assertEqual(self.moves(ret_1d_ticks=0)["1d"]["move_in_adr"], "0.00")

    def test_a_missing_return_is_named_not_zero(self):
        out = recipe.compute([dict(ROW, ret_20d_ticks=None)])
        moves = out["result"]["items"][0]["moves"]
        self.assertEqual(moves["20d"], {"status": "not available", "reason": "missing_return"})
        self.assertEqual(moves["1d"]["status"], "ok")
        self.assertEqual(recipe.exit_code(out), 4)

    def test_rows_without_a_usable_range_are_excluded(self):
        cases = {"missing_adr": {"adr_ticks": None}, "adr_not_positive": {"adr_ticks": 0},
                 "session_not_complete": {"complete": False}, "unknown_session_scope": {"session_scope": "evening"},
                 "invalid_date": {"trade_date": None}, "malformed_row": {"symbol": None}}
        for reason, change in cases.items():
            out = recipe.compute([dict(ROW, **change)])
            self.assertEqual(out["excluded"], [{"index": 0, "reason": reason}])
            self.assertEqual((out["result"]["status"], recipe.exit_code(out)), ("not available", 4))

    def test_each_scope_uses_its_own_range(self):
        out = recipe.compute([ROW, dict(ROW, session_scope="cash", adr_ticks=200)])
        self.assertEqual([i["moves"]["1d"]["move_in_adr"] for i in out["result"]["items"]], ["0.25", "0.50"])
        self.assertEqual([i["moves"]["1d"]["typical_size"] for i in out["result"]["items"]], ["0.5", None])

    def test_two_different_rows_for_one_day_are_both_left_out(self):
        out = recipe.compute([ROW, dict(ROW, ret_1d_ticks=-7), dict(ROW, session_scope="cash")])
        self.assertEqual([e["reason"] for e in out["excluded"]], ["conflicting_duplicate"] * 2)
        self.assertEqual([i["session_scope"] for i in out["result"]["items"]], ["cash"])
        self.assertEqual(recipe.exit_code(out), 4)

    def test_a_bool_or_a_missing_complete_flag_is_not_evidence(self):
        self.assertEqual(recipe.compute([dict(ROW, adr_ticks=True)])["excluded"][0]["reason"], "missing_adr")
        row = {key: value for key, value in ROW.items() if key != "complete"}
        self.assertEqual(recipe.compute([row])["excluded"][0]["reason"], "session_not_complete")

    def test_the_typical_sizes_hold_on_a_random_price(self):
        rng, path, ranges, closes = random.Random(7), 0.0, [], [0.0]
        for _ in range(3000):
            high = low = path
            for _ in range(300):
                path += rng.gauss(0, 1)
                high, low = max(high, path), min(low, path)
            ranges.append(high - low)
            closes.append(path)
        adr = statistics.mean(ranges)
        for days, slack in ((1, 0.05), (5, 0.1), (20, 0.3)):
            size = statistics.mean(abs(closes[n] - closes[n - days]) for n in range(days, len(closes))) / adr
            self.assertAlmostEqual(size, float(recipe.TYPICAL["%dd" % days]), delta=slack)

    def test_cli(self):
        done = run_cli("move-adr", [ROW])
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        self.assertEqual(json.loads(done.stdout)["result"]["items"][0]["moves"]["1d"]["move_in_adr"], "0.25")
        self.assertEqual(run_cli("move-adr", {"rows": [ROW]}).returncode, 0)
        for bad in ({"symbol": "ESc1"}, 7):
            self.assertEqual(run_cli("move-adr", bad).returncode, 2)
        self.assertEqual(run_cli("move-adr", raw="{").returncode, 2)
        self.assertEqual(run_args("move-adr", ["--offline", "--input", missing_path()]).returncode, 2)


if __name__ == "__main__":
    unittest.main()
