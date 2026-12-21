"""Cross-checks for the Q03 scale rules (spec 10.3). Pure, stdlib only, no network."""
import re
from decimal import Decimal, InvalidOperation

# fed_liquidity latest/history: RRP_Balance is USD billions; the other balances are USD millions.
RRP_FIELD = "RRP_Balance"
RRP_FIELD_MILLIONS = "RRP_Balance_millions"
BILLIONS_TO_MILLIONS = Decimal(1000)
RRP_MAX_BILLIONS = Decimal(10) ** 9  # plausibility bound; keeps the product far from overflow
_NUMBER = re.compile(r"[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?")

# query_volatility fields. Different estimators on different bases: never convert one into the other.
VOL_FIELDS = {
    "rv_annualized_fraction": {"estimator": "realised volatility", "basis": "annualised, 252 trading days per year", "unit": "fraction"},
    "gk_daily_fraction": {"estimator": "Garman-Klass", "basis": "daily", "unit": "fraction"},
}
# Options: IV is a Black-76 decimal fraction on the future price, ACT/365F. RR25 and BF25 are
# volatility differences. SR3 volatility is not a rate in bp: do not convert it directly.
IV_CONVENTION = {"model": "Black-76", "underlying": "future price", "unit": "decimal fraction",
                 "day_count": "ACT/365F"}


def _millions(value):
    """RRP billions -> millions; None when missing; ValueError when not a finite number."""
    if value is None:
        return None
    if isinstance(value, bool) or not _NUMBER.fullmatch(str(value)):
        raise ValueError("RRP_Balance is not a plain number")
    try:
        number = Decimal(str(value))
    except InvalidOperation:
        raise ValueError("RRP_Balance is not a plain number") from None
    if abs(number) > RRP_MAX_BILLIONS:
        raise ValueError("RRP_Balance is out of range")
    return number * BILLIONS_TO_MILLIONS


def fed_liquidity_millions(fields):
    """Copy of a fed_liquidity record with RRP_Balance multiplied by 1000 exactly once.

    The converted value moves to RRP_Balance_millions, so a second call finds no
    RRP_Balance and cannot convert it again. Other fields are already in millions.
    """
    out = dict(fields)
    if RRP_FIELD in out:
        value = out.pop(RRP_FIELD)
        out[RRP_FIELD_MILLIONS] = _millions(value)
    return out


def vol_field(name):
    """Definition of a volatility field; unknown names are refused, not guessed."""
    if name not in VOL_FIELDS:
        raise ValueError("unknown volatility field")
    return dict(VOL_FIELDS[name])


def require_same_vol_field(a, b):
    """Refuse to compare or combine two different volatility fields."""
    vol_field(a), vol_field(b)
    if a != b:
        raise ValueError("volatility fields differ in estimator and basis: %s vs %s" % (a, b))
