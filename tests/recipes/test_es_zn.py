import ast
import json
import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal, localcontext

from recipe_loader import CONTRACT_KEYS, RECIPES, load, run_cli

recipe = load("es-zn")
T0 = datetime(2026, 12, 17, 22, 0, tzinfo=timezone.utc)
STEP = timedelta(minutes=5)
# Deterministic returns with real variance.
RETURNS = [Decimal(((i * 7) % 11) - 5) / Decimal(10000) for i in range(200)]


def ts(i):
    return (T0 + i * STEP).strftime("%Y-%m-%dT%H:%M:%SZ")


def bar(symbol, i, close, contract=None, **kw):
    contract = contract or ("ESH7" if symbol == "ESc1" else "ZNH7")
    return dict({"symbol": symbol, "interval": "5m", "closed": True, "ts": ts(i),
                 "contract": contract, "close": str(close)}, **kw)


def prices(start, rets):
    """n+1 closes from n simple returns (price(t) = price(t-1) * (1 + r))."""
    out = [Decimal(start)]
    with localcontext() as ctx:
        ctx.prec = 40
        for r in rets:
            out.append(out[-1] * (1 + r))
    return out


def series(symbol, closes, first=0, contract=None):
    return [bar(symbol, first + i, c, contract) for i, c in enumerate(closes)]


def pair(n, es_rets, zn_rets):
    return series("ESc1", prices("5000", es_rets[:n])) + series("ZNc1", prices("110", zn_rets[:n]))


def corr(out):
    return Decimal(out["result"]["latest"]["correlation"])


class EsZnTest(unittest.TestCase):
    def test_opposite_returns_give_minus_one(self):
        out = recipe.compute(pair(40, RETURNS, [-r for r in RETURNS]))
        self.assertEqual(out["result"]["status"], "ok")
        self.assertLess(abs(corr(out) + 1), Decimal("1e-9"))

    def test_equal_returns_give_plus_one(self):
        out = recipe.compute(pair(40, RETURNS, RETURNS))
        self.assertLess(abs(corr(out) - 1), Decimal("1e-9"))

    def test_window_is_30_pairs_31_closes(self):
        out = recipe.compute(pair(30, RETURNS, RETURNS))  # 31 closes each
        self.assertEqual(len(out["result"]["windows"]), 1)
        w = out["result"]["latest"]
        self.assertEqual((w["pairs"], w["start"], w["end"]), (30, ts(0), ts(30)))
        self.assertEqual(recipe.exit_code(out), 0)
        out = recipe.compute(pair(29, RETURNS, RETURNS))  # 30 closes: one return short
        self.assertEqual(out["result"]["status"], "not available")
        self.assertEqual(out["result"]["reason"], "insufficient_sample")
        self.assertEqual(out["result"]["windows"], [])
        self.assertEqual(recipe.exit_code(out), 4)

    def test_rolling_windows_advance_one_bar(self):
        out = recipe.compute(pair(34, RETURNS, [-r for r in RETURNS]))
        ends = [w["end"] for w in out["result"]["windows"]]
        self.assertEqual(ends, [ts(i) for i in range(30, 35)])

    def test_contract_keys_and_json(self):
        out = recipe.compute(pair(31, RETURNS, RETURNS))
        self.assertEqual(set(out), CONTRACT_KEYS)
        self.assertEqual(out["included"], ["2026-12-17", "2026-12-18"])
        self.assertIn("price returns", out["params"]["zn_returns"])
        json.dumps(out)

    def test_constant_series_is_not_available_never_zero(self):
        for constant in ("ESc1", "ZNc1"):
            rows = pair(35, RETURNS, [-r for r in RETURNS])
            price = [r["close"] for r in rows if r["symbol"] == constant][0]
            rows = [dict(r, close=price) if r["symbol"] == constant else r for r in rows]
            out = recipe.compute(rows)
            self.assertEqual(out["result"]["status"], "not available", constant)
            self.assertEqual(out["result"]["reason"], "zero_variance")
            self.assertIsNone(out["result"]["latest"]["correlation"])
            self.assertEqual(recipe.exit_code(out), 4)

    def test_constant_growth_noise_is_still_zero_variance(self):
        rows = series("ESc1", prices("5000", RETURNS[:35])) + series("ZNc1", prices("110", [Decimal("0.001")] * 35))
        self.assertEqual(recipe.compute(rows)["result"]["reason"], "zero_variance")

    def test_missing_bar_resets_window(self):
        rows = [r for r in pair(80, RETURNS, [-r for r in RETURNS]) if not (r["symbol"] == "ESc1" and r["ts"] == ts(40))]
        out = recipe.compute(rows)
        gap = [a for a in out["result"]["anomalies"] if a["type"] == "gap"]
        self.assertEqual([(g["from"], g["to"]) for g in gap], [(ts(39), ts(41))])
        for w in out["result"]["windows"]:  # no window spans the missing bar
            self.assertFalse(w["start"] <= ts(40) <= w["end"], w)
        self.assertEqual([w["end"] for w in out["result"]["windows"]][-1], ts(80))
        first_after = [w["end"] for w in out["result"]["windows"] if w["end"] > ts(40)][0]
        self.assertEqual(first_after, ts(71))  # 41 + 30 returns
        self.assertEqual(out["result"]["status"], "ok")  # latest window is current
        self.assertEqual(recipe.exit_code(out), 4)
        self.assertTrue(any("no counterpart" in x for x in out["warnings"]))

    def test_stale_window_before_reset_is_not_the_current_value(self):
        rows = [r for r in pair(60, RETURNS, [-r for r in RETURNS]) if r["ts"] != ts(45)]
        out = recipe.compute(rows)
        self.assertEqual(out["result"]["status"], "not available")
        self.assertEqual(out["result"]["reason"], "insufficient_sample_since_reset")
        self.assertIsNone(out["result"]["latest"])
        self.assertEqual(out["result"]["last_window"]["end"], ts(44))
        self.assertEqual(recipe.exit_code(out), 4)

    def test_gap_leaves_short_run_not_available(self):
        rows = [r for r in pair(45, RETURNS, [-r for r in RETURNS]) if r["ts"] != ts(20)]
        out = recipe.compute(rows)  # runs of 20 and 25 closes, none reaches 31
        self.assertEqual(out["result"]["reason"], "insufficient_sample")
        self.assertIn("longest run has", out["result"]["detail"])

    def test_roll_crossing_resets_window(self):
        es = series("ESc1", prices("5000", RETURNS[:40]))
        # ES contract changes at bar 30
        es = [dict(b, contract="ESM7") if b["ts"] >= ts(30) else b for b in es]
        rows = es + series("ZNc1", prices("110", [-r for r in RETURNS[:40]]))
        out = recipe.compute(rows)
        rolls = [a for a in out["result"]["anomalies"] if a["type"] == "roll"]
        self.assertEqual([(a["at"], a["symbols"]) for a in rolls], [(ts(30), ["ESc1"])])
        # The jump across the roll is never a return: no window ends before 30 + 30 returns.
        self.assertEqual(out["result"]["windows"], [])
        self.assertEqual(out["result"]["reason"], "insufficient_sample")
        longer = recipe.compute([dict(b, contract="ESM7") if b["symbol"] == "ESc1" and b["ts"] >= ts(30) else b
                                 for b in pair(70, RETURNS, [-r for r in RETURNS])])
        self.assertEqual(min(w["end"] for w in longer["result"]["windows"]), ts(60))
        self.assertLess(abs(corr(longer) + 1), Decimal("1e-9"))

    def test_invalid_rows_are_excluded_with_reasons(self):
        good = bar("ESc1", 0, "5000")
        cases = {
            "bar_not_closed": dict(good, closed=False),
            "interval_not_5m": dict(good, interval="1m"),
            "timestamp_not_utc": dict(good, ts="2026-12-17T14:00:00+02:00"),
            "off_5m_grid": dict(good, ts="2026-12-17T14:03:00Z"),
            "invalid_timestamp": dict(good, ts="yesterday"),
            "missing_contract": dict(good, contract=None),
            "invalid_price": dict(good, close=None),
            "unknown_symbol": dict(good, symbol="CLc1"),
            "malformed_row": "oops",
        }
        for reason, bad in cases.items():
            with self.subTest(reason):
                out = recipe.compute([bad])
                self.assertEqual([e["reason"] for e in out["excluded"]], [reason])
        for price in ("0", "-1", "NaN", "Infinity", True):
            self.assertEqual(recipe.compute([dict(good, close=price)])["excluded"][0]["reason"], "invalid_price")
        naive = recipe.compute([dict(good, ts="2026-12-17T14:00:00")])
        self.assertEqual(naive["excluded"][0]["reason"], "timestamp_not_utc")

    def test_duplicates(self):
        rows = pair(31, RETURNS, RETURNS)
        out = recipe.compute(rows + [dict(rows[3])])
        self.assertEqual(out["excluded"], [])
        self.assertEqual(out["result"]["status"], "ok")
        conflicting = recipe.compute(rows + [dict(rows[3], close="1.5")])
        self.assertEqual({e["reason"] for e in conflicting["excluded"]}, {"conflicting_duplicate"})
        self.assertEqual(len(conflicting["excluded"]), 2)
        self.assertEqual(conflicting["result"]["status"], "not available")  # removed bar = gap

    def test_stdlib_only_imports(self):
        tree = ast.parse((RECIPES / "es-zn/recipe.py").read_text(encoding="utf-8"))
        names = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        names |= {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        self.assertLessEqual(names, {"argparse", "json", "re", "sys", "datetime", "decimal"})

    def test_wrong_shape_raises(self):
        for bad in (None, {}, "x"):
            with self.assertRaises(recipe.InputError):
                recipe.compute(bad)
        self.assertEqual(recipe.compute([])["result"]["reason"], "insufficient_sample")


class EsZnCliTest(unittest.TestCase):
    def test_ok_exit_0(self):
        proc = run_cli("es-zn", pair(31, RETURNS, [-r for r in RETURNS]))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertLess(abs(Decimal(json.loads(proc.stdout)["result"]["latest"]["correlation"]) + 1), Decimal("1e-9"))

    def test_float_literals_in_json_stay_exact(self):
        rows = [dict(r, close=float(r["close"])) for r in pair(31, RETURNS, [-r for r in RETURNS])]
        self.assertEqual(run_cli("es-zn", rows).returncode, 0)

    def test_insufficient_exit_4(self):
        proc = run_cli("es-zn", {"rows": pair(10, RETURNS, RETURNS)})
        self.assertEqual(proc.returncode, 4)
        self.assertEqual(json.loads(proc.stdout)["result"]["reason"], "insufficient_sample")

    def test_invalid_input_exit_2(self):
        for raw in ("{", json.dumps({"rows": "PRIVATE-X"})):
            proc = run_cli("es-zn", raw=raw)
            self.assertEqual(proc.returncode, 2)
            self.assertNotIn("PRIVATE-X", proc.stdout + proc.stderr)


if __name__ == "__main__":
    unittest.main()
