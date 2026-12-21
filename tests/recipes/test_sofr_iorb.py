import ast
import json
import unittest
from decimal import Decimal

from recipe_loader import CONTRACT_KEYS, RECIPES, load, missing_path, run_args, run_cli

recipe = load("sofr-iorb")

SAMPLE = {"unit": "percent", "status": "ok", "sofr_date": "2026-12-17", "iorb_date": "2026-12-17",
          "sofr": "4.17", "iorb": "4.15"}


def row(**kw):
    return dict(SAMPLE, **kw)


class SofrIorbTest(unittest.TestCase):
    def test_positive_and_negative_spec_sample(self):
        out = recipe.compute([SAMPLE, row(sofr_date="2026-12-18", iorb_date="2026-12-18", sofr="4.13")])
        self.assertEqual([p["spread_bp"] for p in out["result"]["series"]], ["2", "-2"])
        self.assertEqual(out["result"]["status"], "ok")
        self.assertEqual(out["result"]["latest"], {"date": "2026-12-18", "spread_bp": "-2"})
        self.assertEqual(out["excluded"], [])
        self.assertEqual(recipe.exit_code(out), 0)

    def test_decimal_exact_and_sign_is_sofr_minus_iorb(self):
        out = recipe.compute([row(sofr="4.1", iorb="4.15")])
        self.assertEqual(out["result"]["latest"]["spread_bp"], "-5")
        out = recipe.compute([row(sofr=4.35, iorb=4.15)])  # floats go through str, not binary
        self.assertEqual(Decimal(out["result"]["latest"]["spread_bp"]), Decimal("20"))
        out = recipe.compute([row(sofr="4.15", iorb="4.15")])
        self.assertEqual(out["result"]["latest"]["spread_bp"], "0")

    def test_contract_keys(self):
        out = recipe.compute([SAMPLE])
        self.assertEqual(set(out), CONTRACT_KEYS)
        self.assertEqual(out["included"], ["2026-12-17"])
        self.assertEqual(out["version"], recipe.VERSION)
        json.dumps(out)  # JSON ready, no Decimal objects

    def test_negative_cases_are_excluded_never_zero_filled(self):
        cases = {
            "date_mismatch": row(iorb_date="2026-12-16"),
            "missing_value": row(sofr=None),
            "status_not_ok": row(status="stale"),
            "unit_not_percent": row(unit="bp"),
            "missing_date": row(sofr_date=None),
            "invalid_date": row(sofr_date="17/12/2026", iorb_date="17/12/2026"),
            "invalid_number": row(sofr="abc"),
            "malformed_row": "not a row",
        }
        for reason, bad in cases.items():
            with self.subTest(reason):
                out = recipe.compute([bad])
                self.assertEqual([e["reason"] for e in out["excluded"]], [reason])
                self.assertEqual(out["result"]["status"], "not available")
                self.assertEqual(out["result"]["series"], [])
                self.assertEqual(recipe.exit_code(out), 4)
        for bad in ("NaN", "Infinity"):
            self.assertEqual(recipe.compute([row(sofr=bad)])["excluded"][0]["reason"], "invalid_number")

    def test_strict_numbers_and_plausible_range(self):
        cases = {"4_17": "invalid_number", "1e999999": "rate_out_of_range", "-1e999999": "rate_out_of_range",
                 "100.01": "rate_out_of_range", "-50.01": "rate_out_of_range", " 4.17": "invalid_number",
                 "4.17 ": "invalid_number", "": "invalid_number", ".": "invalid_number", "1e": "invalid_number"}
        for value, reason in cases.items():
            with self.subTest(value):
                out = recipe.compute([row(sofr=value)])
                self.assertEqual([e["reason"] for e in out["excluded"]], [reason])
        for value in ("100", "-50", "+4.17", ".5", "4.", "417e-2", "4.17E0"):
            self.assertEqual(recipe.compute([row(sofr=value)])["excluded"], [], value)
        self.assertEqual(recipe.compute([row(sofr="417e-2")])["result"]["latest"]["spread_bp"], "2")

    def test_partial_evidence_keeps_good_rows_and_flags_exit_4(self):
        out = recipe.compute([SAMPLE, row(sofr_date="2026-12-18", status="stale")])
        self.assertEqual(out["included"], ["2026-12-17"])
        self.assertEqual(out["excluded"], [{"index": 1, "reason": "status_not_ok"}])
        self.assertEqual(recipe.exit_code(out), 4)

    def test_duplicate_check_compares_inputs_not_the_spread(self):
        out = recipe.compute([SAMPLE, row(sofr="4.40", iorb="4.38")])  # both spreads are 2 bp
        self.assertEqual(out["included"], [])
        self.assertEqual({e["reason"] for e in out["excluded"]}, {"conflicting_duplicate"})
        out = recipe.compute([SAMPLE, row(sofr="4.170", iorb="4.150")])  # same numbers, other spelling
        self.assertEqual((out["included"], out["excluded"]), (["2026-12-17"], []))

    def test_dates_are_strict_and_compared_parsed(self):
        out = recipe.compute([row(sofr_date="20261217", iorb_date="2026-12-17")])
        self.assertEqual(out["excluded"][0]["reason"], "invalid_date")
        out = recipe.compute([row(sofr_date="2026-W51-4", iorb_date="2026-W51-4")])
        self.assertEqual(out["excluded"][0]["reason"], "invalid_date")

    def test_ascending_order_and_no_gap_fill(self):
        dates = ["2026-12-17", "2026-12-11", "2026-12-15"]
        out = recipe.compute([row(sofr_date=d, iorb_date=d) for d in dates])
        self.assertEqual(out["included"], ["2026-12-11", "2026-12-15", "2026-12-17"])
        self.assertEqual(len(out["result"]["series"]), 3)  # the days between are not invented

    def test_duplicates(self):
        out = recipe.compute([SAMPLE, dict(SAMPLE)])
        self.assertEqual(out["included"], ["2026-12-17"])
        self.assertEqual(out["excluded"], [])
        out = recipe.compute([SAMPLE, row(sofr="4.20")])
        self.assertEqual(out["included"], [])
        self.assertEqual({e["reason"] for e in out["excluded"]}, {"conflicting_duplicate"})

    def test_empty_and_wrong_shape(self):
        out = recipe.compute([])
        self.assertEqual(out["result"]["status"], "not available")
        self.assertEqual(recipe.exit_code(out), 4)
        for bad in (None, {"rows": []}, "x", 3):
            with self.assertRaises(recipe.InputError):
                recipe.compute(bad)

    def test_stdlib_only_no_network_modules(self):
        tree = ast.parse((RECIPES / "sofr-iorb/recipe.py").read_text(encoding="utf-8"))
        names = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        qc = ast.parse((RECIPES / "sofr-iorb/quant_checks.py").read_text(encoding="utf-8"))
        self.assertEqual({n.module for n in ast.walk(qc) if isinstance(n, ast.ImportFrom)}, {"decimal"})
        names |= {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        self.assertLessEqual(names, {"argparse", "json", "re", "sys", "datetime", "decimal"})


class SofrIorbCliTest(unittest.TestCase):
    def test_float_literals_in_json_stay_exact(self):
        proc = run_cli("sofr-iorb", raw='[{"unit":"percent","status":"ok","sofr_date":"2026-12-17",'
                                        '"iorb_date":"2026-12-17","sofr":0.1,"iorb":0.3}]')
        self.assertEqual(json.loads(proc.stdout)["result"]["latest"]["spread_bp"], "-20")

    def test_ok_exit_0_json_on_stdout(self):
        proc = run_cli("sofr-iorb", [SAMPLE])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(proc.stdout)["result"]["latest"]["spread_bp"], "2")
        self.assertEqual(proc.stderr, "")

    def test_rows_wrapper_accepted(self):
        self.assertEqual(run_cli("sofr-iorb", {"rows": [SAMPLE]}).returncode, 0)

    def test_partial_exit_4_still_prints_json(self):
        proc = run_cli("sofr-iorb", [SAMPLE, row(sofr=None, sofr_date="2026-12-18", iorb_date="2026-12-18")])
        self.assertEqual(proc.returncode, 4)
        self.assertEqual(json.loads(proc.stdout)["excluded"][0]["reason"], "missing_value")

    def test_invalid_input_exit_2_without_echo(self):
        secret = "PRIVATE-TEXT-123"
        for raw in ("{not json " + secret, json.dumps({"rows": secret}), json.dumps(secret)):
            proc = run_cli("sofr-iorb", raw=raw)
            self.assertEqual(proc.returncode, 2, raw)
            self.assertNotIn(secret, proc.stdout + proc.stderr)

    def test_missing_offline_flag_or_file_exit_2(self):
        self.assertEqual(run_args("sofr-iorb", ["--input", "x.json"]).returncode, 2)
        self.assertEqual(run_args("sofr-iorb", ["--offline", "--input", missing_path()]).returncode, 2)

    def test_overflow_and_underscore_inputs_stay_on_exit_codes(self):
        bad = ('[{"unit":"percent","status":"ok","sofr_date":"2026-12-17","iorb_date":"2026-12-17",'
               '"sofr":"%s","iorb":"4.15"}]')
        for value in ("1e999999", "1e99999999999999999999", "-1e999999", "4_17", " 4.17", "0x10"):
            with self.subTest(value):
                proc = run_cli("sofr-iorb", raw=bad % value)
                self.assertEqual(proc.returncode, 4, proc.stderr)
                self.assertNotIn("Traceback", proc.stderr)
                self.assertEqual(proc.stderr, "")
                self.assertEqual(len(json.loads(proc.stdout)["excluded"]), 1)


if __name__ == "__main__":
    unittest.main()
