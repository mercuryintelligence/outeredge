#!/usr/bin/env python3
"""z-score of the latest daily close, offline, for any future or spread.

    z = (close - mean) / sample standard deviation, over the last N trade dates

Pure and stdlib only: no network, no credentials, no reads other than --input.
    python3 recipe.py --offline --input bars.json
Exit codes: 0 ok, 2 invalid input, 4 insufficient or partial evidence.
Input, with the rows exactly as query_candles (interval 1d) or query_rates (history, daily) returns them:
    {"window": 20, "as_of": "2026-12-26T00:22:35Z", "closed_dates": ["2026-11-26", "2026-12-25"],
     "rows": [{"timestamp": "2026-12-23T23:00:00Z", "close": 7490.25,
               "source_contract": "ESH27", "factor_generation": 5}, ...]}
"""
import argparse
import json
import re
import sys
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation, localcontext

METHOD = "daily_close_zscore"
VERSION = "1.0.0"
WINDOW_DEFAULT, WINDOW_MIN, WINDOW_MAX = 20, 5, 1000
SESSION = timedelta(hours=23)      # a daily bar is complete 23 hours after its start
BUILD_DELAY = timedelta(hours=12)  # adjusted daily bars are built some hours after the close
# A trade date starts on the evening before (17:00 Chicago): 22:00 or 23:00 UTC + 7 h is the trade date.
# A session that starts before a holiday runs on into the next trade date (Thanksgiving: Wednesday evening to
# Friday). Its bar starts on the holiday by this rule, so a bar on a closed date moves to the next trade date.
TO_TRADE_DATE = timedelta(hours=7)
PRICE_LIMIT = Decimal("1e12")
MIN_RELATIVE_STDEV = Decimal("1e-12")
READING = ("Distance of the latest close from its own average, in standard deviations. On a price that moves at "
           "random, about 10 of 100 days are beyond +2 or -2 with a 20-day window (60 days: 14, 250 days: 15), "
           "so such a value alone does not say that the price will return.")
PARAMS = {
    "formula": "(close - mean) / sample standard deviation (n - 1)",
    "window_unit": "trade dates, the latest close included",
    "expected_dates": "every weekday that is not in closed_dates",
    "holiday_session": "a bar that starts on a closed date counts for the next trade date, if that has no own bar; "
                       "any other bar on a closed date gives no value",
    "gap_fill": "none: a window with a missing trade date gives no value",
}
_DAY = re.compile(r"\d{4}-\d{2}-\d{2}")
_TS = re.compile(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\.\d+)?(?:Z|\+00:00)")
_NUMBER = re.compile(r"[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?")


class InputError(ValueError):
    """The input object cannot be used (exit 2). Never carries row content."""


def _day(text):
    try:
        return date.fromisoformat(text) if isinstance(text, str) and _DAY.fullmatch(text) else None
    except ValueError:
        return None


def _utc(text):
    match = _TS.fullmatch(text) if isinstance(text, str) else None
    try:
        return datetime.fromisoformat(match.group(1)).replace(tzinfo=timezone.utc) if match else None
    except ValueError:
        return None


def _price(value):
    """Finite Decimal; zero and negative values are allowed, because spreads have them."""
    if value is None or isinstance(value, bool) or not _NUMBER.fullmatch(str(value)):
        return None
    try:
        number = Decimal(str(value))
    except InvalidOperation:
        return None
    return number if abs(number) <= PRICE_LIMIT else None


def _field(row, *names):
    """First of the named fields that has a value: candles say close, stored spreads say spread_price."""
    return next((row[name] for name in names if row.get(name) is not None), None)


def _stale(row):
    """A stored spread whose price, or the price of one leg, was too old at the close or not measured (no legs)."""
    legs = row.get("legs") if isinstance(row.get("legs"), list) else []
    return (row.get("stale") is True or row.get("status") in ("stale", "unavailable") or row.get("legs") == []
            or any(isinstance(leg, dict) and leg.get("stale") is True for leg in legs))


def _start(day):
    """Start of a trade date in UTC (evening before, winter time)."""
    return datetime(day.year, day.month, day.day, tzinfo=timezone.utc) - timedelta(hours=1)


def _row_day(row):
    """Trade date of a row: its trade_date field, else from the start of the bar."""
    if not isinstance(row, dict):
        return None
    start = _utc(_field(row, "timestamp", "asof_ts"))
    return _day(row.get("trade_date")) or ((start + TO_TRADE_DATE).date() if start else None)


def _next_open(day, closed):
    while day.weekday() > 4 or day in closed:
        day += timedelta(days=1)
    return day


def _check(row, as_of, closed, own):
    """Return (day, (close, contract, generation), None) for a usable row, else (day_or_None, None, reason)."""
    if not isinstance(row, dict):
        return None, None, "malformed_row"
    day = _row_day(row)
    if day is None:
        return None, None, "invalid_date"
    if day.weekday() > 4:
        return day, None, "weekend_date"
    if day in closed:
        target = _next_open(day, closed)
        named = [d for d in closed if day <= d < target and d.weekday() < 5]
        if _day(row.get("trade_date")) or target in own or len(named) > 1:
            return day, None, "bar_on_closed_date"
        day = target
    if row.get("complete") is False or _start(day) + SESSION > as_of:
        return day, None, "bar_not_complete"
    if _stale(row):
        return day, None, "stale_price"
    close = _price(_field(row, "close", "spread_price"))
    if close is None:
        return day, None, "invalid_price"
    # A stored spread keeps its spread_id over a roll and its prices are raw: the leg symbols show the roll.
    legs = tuple(row.get(name) for name in ("spread_id", "front_symbol", "back_symbol"))
    contract = row.get("source_contract") or (legs if any(legs) else None)
    return day, (close, contract, row.get("factor_generation")), None


def _missing(first, last, have, closed):
    """Expected trade dates from first to last that have no usable bar."""
    span = (first + timedelta(days=n) for n in range((last - first).days + 1))
    return [d for d in span if d.weekday() < 5 and d not in closed and d not in have]


def _fmt(value, step):
    return format(value.quantize(Decimal(step)).normalize() + 0, "f")


def _score(days, bars, closed, clash):
    """One window: a dict with z, or a dict with the reason why there is none."""
    head = {"date": days[-1].isoformat(), "from": days[0].isoformat()}
    inside = [d for d in clash if head["from"] <= d <= head["date"]]
    if inside:  # closed_dates does not fit this market, or the store holds an extra bar
        return dict(head, reason="bar_on_closed_date", dates=inside)
    missing = _missing(days[0], days[-1], bars, closed)
    if missing:
        return dict(head, reason="gap_in_window", missing_dates=[d.isoformat() for d in missing])
    closes = [bars[d][0] for d in days]
    if len({bars[d][2] for d in days}) > 1:
        return dict(head, reason="mixed_generation")  # pages of two builds of the adjusted series
    if len({bars[d][1] for d in days} - {None}) > 1 and bars[days[-1]][2] is None:
        return dict(head, reason="roll_not_adjusted")
    mean = sum(closes) / len(closes)
    stdev = (sum((c - mean) ** 2 for c in closes) / (len(closes) - 1)).sqrt()
    if stdev <= MIN_RELATIVE_STDEV * max(abs(mean), Decimal(1)):
        return dict(head, reason="zero_variance")
    return dict(head, z=_fmt((closes[-1] - mean) / stdev, "0.0001"), close=_fmt(closes[-1], "0.00000001"),
                mean=_fmt(mean, "0.00000001"), stdev=_fmt(stdev, "0.00000001"))


def compute(rows, window=WINDOW_DEFAULT, as_of=None, closed_dates=()):
    """Daily bars in, method/version/params/included/excluded/result/warnings out."""
    if not isinstance(rows, list):
        raise InputError("rows must be a list of objects")
    if isinstance(window, bool) or not isinstance(window, int) or not WINDOW_MIN <= window <= WINDOW_MAX:
        raise InputError("window must be a whole number from %d to %d" % (WINDOW_MIN, WINDOW_MAX))
    now = _utc(as_of)
    if now is None:
        raise InputError("as_of must be the UTC time of the read, for example 2026-12-26T00:22:35Z")
    closed = {_day(d) for d in closed_dates} if isinstance(closed_dates, (list, tuple)) else {None}
    if None in closed:
        raise InputError("closed_dates must be a list of YYYY-MM-DD dates")

    excluded, found, warnings = [], {}, []
    own = {_row_day(row) for row in rows}
    for index, row in enumerate(rows):
        day, bar, reason = _check(row, now, closed, own)
        if reason:
            excluded.append(dict({"index": index, "reason": reason}, **({"date": day.isoformat()} if day else {})))
        else:
            found.setdefault(day, []).append((index, bar))
            if day != _row_day(row):
                warnings.append("the bar of closed date %s counts for %s; right only for a joined holiday session"
                                % (_row_day(row).isoformat(), day.isoformat()))
    bars = {}
    for day, entries in found.items():
        if len({bar for _, bar in entries}) > 1:
            excluded += [{"index": i, "date": day.isoformat(), "reason": "conflicting_duplicate"} for i, _ in entries]
        else:
            bars[day] = entries[0][1]
    excluded.sort(key=lambda item: item["index"])
    clash = sorted({item["date"] for item in excluded if item["reason"] == "bar_on_closed_date"})

    days = sorted(bars)
    with localcontext() as ctx:
        ctx.prec = 28
        scores = [_score(days[i - window:i], bars, closed, clash) for i in range(window, len(days) + 1)]
    series = [{"date": s["date"], "z": s["z"]} for s in scores if "z" in s]
    result = {"status": "not available", "window": window}
    if not scores:
        result.update(reason="insufficient_history", detail="need %d trade dates, got %d" % (window, len(days)))
    else:
        after = [d for d in _missing(days[-1], now.date(), bars, closed) if _start(d) + SESSION <= now]
        late = [d for d in after if _start(d) + SESSION + BUILD_DELAY <= now]
        if clash and clash[-1] > scores[-1]["date"]:
            result.update(reason="bar_on_closed_date", dates=clash[-1:], last_window=scores[-1])
        elif late:
            result.update(reason="newest_bar_missing", missing_dates=[d.isoformat() for d in late], last_window=scores[-1])
        elif "reason" in scores[-1]:
            result.update(scores[-1])
        else:
            result.update(scores[-1], status="ok")
            if after:
                warnings.append("no usable bar for %s; the value is for %s" % (after[-1].isoformat(), scores[-1]["date"]))
    result["series"] = series
    result["reading"] = READING
    if excluded:
        warnings.append("%d of %d rows excluded; no value was filled in" % (len(excluded), len(rows)))
    return {"method": METHOD, "version": VERSION,
            "params": dict(PARAMS, window=window, as_of=as_of, closed_dates=sorted(d.isoformat() for d in closed)),
            "included": [d.isoformat() for d in days], "excluded": excluded, "result": result, "warnings": warnings}


def exit_code(output):
    """0 when the latest value is there. The unfinished bar and weekend bars are expected exclusions."""
    expected = {"bar_not_complete", "weekend_date"}
    clean = all(item["reason"] in expected for item in output["excluded"])
    return 0 if output["result"]["status"] == "ok" and clean else 4


def main(argv=None):
    parser = argparse.ArgumentParser(description="z-score of the latest daily close, offline.")
    parser.add_argument("--offline", action="store_true", required=True,
                        help="compute on --input only; no login, no network")
    parser.add_argument("--input", required=True, help="JSON file with rows, as_of, window and closed_dates")
    args = parser.parse_args(argv)
    try:
        with open(args.input, encoding="utf-8") as handle:
            data = json.load(handle, parse_float=Decimal)
        if not isinstance(data, dict):
            raise InputError("the input must be an object with rows and as_of")
        output = compute(data.get("rows"), data.get("window", WINDOW_DEFAULT), data.get("as_of"),
                         data.get("closed_dates", []))
    except InputError as error:
        print("error: invalid input: %s" % error, file=sys.stderr)
        return 2
    except (OSError, ValueError, ArithmeticError, TypeError, RecursionError) as error:
        bad = isinstance(error, (json.JSONDecodeError, ArithmeticError, TypeError, RecursionError))
        print("error: %s" % ("invalid input" if bad else "cannot read input"), file=sys.stderr)
        return 2
    json.dump(output, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return exit_code(output)


if __name__ == "__main__":
    sys.exit(main())
