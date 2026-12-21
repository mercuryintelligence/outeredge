import unittest
from decimal import Decimal

from recipe_loader import load

q = load("sofr-iorb", "quant_checks.py")


class Q03Test(unittest.TestCase):
    def test_rrp_converted_once_from_billions_to_millions(self):
        rec = {"RRP_Balance": "150.5", "TGA_Balance": 700000, "Fed_Total_Assets": 6500000, "Net_Liquidity": 5000000}
        once = q.fed_liquidity_millions(rec)
        self.assertEqual(once["RRP_Balance_millions"], Decimal("150500.0"))
        self.assertNotIn("RRP_Balance", once)
        self.assertEqual((once["TGA_Balance"], once["Fed_Total_Assets"], once["Net_Liquidity"]),
                         (700000, 6500000, 5000000))
        twice = q.fed_liquidity_millions(once)
        self.assertEqual(twice["RRP_Balance_millions"], Decimal("150500.0"))  # not x1000 again
        self.assertEqual(rec["RRP_Balance"], "150.5")  # input untouched

    def test_missing_rrp_stays_missing(self):
        self.assertIsNone(q.fed_liquidity_millions({"RRP_Balance": None})["RRP_Balance_millions"])
        self.assertNotIn("RRP_Balance_millions", q.fed_liquidity_millions({"TGA_Balance": 1}))

    def test_bad_rrp_values_raise_valueerror(self):
        for bad in ("abc", True, "NaN", "Infinity"):
            with self.assertRaises(ValueError):
                q.fed_liquidity_millions({"RRP_Balance": bad})

    def test_rv_and_gk_are_different_fields(self):
        self.assertEqual(q.vol_field("rv_annualized_fraction")["basis"], "annualised, 252 days")
        self.assertEqual(q.vol_field("gk_daily_fraction")["basis"], "daily")
        q.require_same_vol_field("gk_daily_fraction", "gk_daily_fraction")
        with self.assertRaises(ValueError):
            q.require_same_vol_field("rv_annualized_fraction", "gk_daily_fraction")
        with self.assertRaises(ValueError):
            q.vol_field("rv")

    def test_iv_convention(self):
        self.assertEqual(q.IV_CONVENTION, {"model": "Black-76", "underlying": "future price",
                                           "unit": "decimal fraction", "day_count": "ACT/365F"})


if __name__ == "__main__":
    unittest.main()
