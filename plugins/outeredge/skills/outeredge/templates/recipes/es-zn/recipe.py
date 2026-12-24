#!/usr/bin/env python3
"""Rolling Pearson correlation of ES and ZN 5-minute returns, offline (spec 10.3).

Pure and stdlib only: no network, no credentials, no reads other than --input.
    python3 recipe.py --offline --input bars.json
Exit codes: 0 ok, 2 invalid input, 4 insufficient or partial evidence.
Rows are normalised closed 5-minute bars:
    {"symbol": "ESc1"|"ZNc1", "interval": "5m", "closed": true,
     "ts": "2026-12-17T14:30:00Z", "contract": "ESH27", "close": "5000.25"}
"""
import argparse
import json
import re
import sys
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation, localcontext

METHOD = "es_zn_rolling_correlation"
VERSION = "1.0.0"
BAR = timedelta(minutes=5)
WINDOW_PAIRS = 30
MIN_VARIANCE = Decimal("1e-18")
SYMBOLS = ("ESc1", "ZNc1")
PARAMS = {
    "symbols": list(SYMBOLS),
    "interval": "5m",
    "timestamps": "UTC, bar start, closed bars only",
    "return": "simple, P(t) / P(t-1) - 1, consecutive valid bars in both series",
    "window_pairs": WINDOW_PAIRS,
    "window_closes": WINDOW_PAIRS + 1,
    "reset": "gap, missing bar or contract change (roll) in either series",
    "correlation": "Pearson",
    "min_variance": str(MIN_VARIANCE),
    "zn_returns": "futures price returns, not bond yield changes",
    "gap_fill": "none",
    "expected_breaks": "weekend and daily Globex break (17:00-18:00 US Eastern): reset the window, not an anomaly",
    "price_range": ["1e-9", "1e12"],
}
_NUMBER = re.compile(r"[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?")
PRICE_MIN, PRICE_MAX = Decimal("1e-9"), Decimal("1e12")
_ALIASES = ("ESC1", "ZNC1")
_TS = re.compile(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(Z|[+-]\d{2}:\d{2})?")


class InputError(ValueError):
    """The input is not a list of rows (exit 2). Never carries row content."""


def _iso(moment):
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_ts(text):
    """Return (datetime, None) for an on-grid UTC timestamp, else (None, reason)."""
    match = _TS.fullmatch(text) if isinstance(text, str) else None
    if not match:
        return None, "invalid_timestamp"
    if match.group(2) not in ("Z", "+00:00"):
        return None, "timestamp_not_utc"
    try:
        moment = datetime.strptime(match.group(1), "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)
    except ValueError:
        return None, "invalid_timestamp"
    if moment.second or moment.minute % 5:
        return None, "off_5m_grid"
    return moment, None


def _price(value):
    """Return (Decimal, None) or (None, reason). Strict format; bounded so no return can overflow."""
    if value is None or isinstance(value, bool) or not _NUMBER.fullmatch(str(value)):
        return None, "invalid_price"
    try:
        number = Decimal(str(value))
    except InvalidOperation:
        return None, "invalid_price"
    if number <= 0:
        return None, "invalid_price"
    if not PRICE_MIN <= number <= PRICE_MAX:
        return None, "price_out_of_range"
    return number, None


def _check(row):
    """Return (bar, None) or (partial_bar_info, reason); bar = (symbol, ts, contract, close)."""
    if not isinstance(row, dict):
        return {}, "malformed_row"
    symbol = row.get("symbol")
    if symbol not in SYMBOLS:
        return {}, "unknown_symbol"
    info = {"symbol": symbol}
    if row.get("interval") != "5m":
        return info, "interval_not_5m"
    moment, reason = _parse_ts(row.get("ts"))
    if reason:
        return info, reason
    info["ts"] = _iso(moment)
    if row.get("closed") is not True:
        return info, "bar_not_closed"
    contract = row.get("contract")
    if not isinstance(contract, str) or not contract.strip():
        return info, "missing_contract"
    if contract.strip().upper() in _ALIASES:
        return info, "contract_is_continuous_alias"
    close, reason = _price(row.get("close"))
    if reason:
        return info, reason
    return (symbol, moment, contract.strip(), close), None


def _us_dst(moment):
    """True while US daylight time applies (second Sunday of March to first Sunday of November)."""
    march = date(moment.year, 3, 1)
    start = datetime(moment.year, 3, 1 + (6 - march.weekday()) % 7 + 7, 7, tzinfo=timezone.utc)  # 02:00 EST
    november = date(moment.year, 11, 1)
    end = datetime(moment.year, 11, 1 + (6 - november.weekday()) % 7, 6, tzinfo=timezone.utc)  # 02:00 EDT
    return start <= moment < end


def _market_closed(moment):
    """Is the bar starting at this UTC time inside the weekend or daily Globex closure?

    Closed from Friday 17:00 to Sunday 18:00 US Eastern, and 17:00-18:00 Monday to Thursday.
    Exchange holidays are not modelled: a holiday gap is reported as unexpected.
    """
    local = moment + timedelta(hours=-4 if _us_dst(moment) else -5)
    day, hour = local.weekday(), local.hour
    return day == 5 or (day == 4 and hour >= 17) or (day == 6 and hour < 18) or (day < 4 and hour == 17)


def _expected_gap(prev, moment):
    """True when every missing bar between two aligned bars falls in a closure."""
    missing = (moment - prev) // BAR - 1
    return missing <= 3 * 288 and all(_market_closed(prev + k * BAR) for k in range(1, missing + 1))


def _pearson(xs, ys):
    """Return (correlation_str, None) or (None, reason)."""
    n = Decimal(len(xs))
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    if sxx / n < MIN_VARIANCE or syy / n < MIN_VARIANCE:
        return None, "zero_variance"
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    return format((sxy / (sxx * syy).sqrt()).quantize(Decimal("0.0000000001")), "f"), None


def compute(rows):
    """Closed 5m bars in, method/version/params/included/excluded/result/warnings out."""
    if not isinstance(rows, list):
        raise InputError("rows must be a list of objects")
    excluded, groups = [], {}
    for index, row in enumerate(rows):
        bar, reason = _check(row)
        if reason:
            excluded.append(dict(bar, index=index, reason=reason))
        else:
            groups.setdefault((bar[0], bar[1]), []).append((index, bar))
    bars = {symbol: {} for symbol in SYMBOLS}
    duplicates = 0
    for (symbol, moment), entries in groups.items():
        if len({(b[2], b[3]) for _, b in entries}) > 1:
            excluded.extend({"index": i, "symbol": symbol, "ts": _iso(moment),
                             "reason": "conflicting_duplicate"} for i, _ in entries)
            continue
        duplicates += len(entries) - 1
        bars[symbol][moment] = entries[0][1]
    excluded.sort(key=lambda item: item["index"])

    common = sorted(set(bars["ESc1"]) & set(bars["ZNc1"]))
    unaligned = sum(len(v) for v in bars.values()) - 2 * len(common)
    anomalies, breaks, windows, dates = [], [], [], set()
    run_x, run_y, longest, prev = [], [], 0, None
    with localcontext() as ctx:
        ctx.prec = 28
        for moment in common:
            es, zn = bars["ESc1"][moment], bars["ZNc1"][moment]
            if prev is not None:
                before = (bars["ESc1"][prev], bars["ZNc1"][prev])
                broken = False
                if moment - prev != BAR:
                    kind = breaks if _expected_gap(prev, moment) else anomalies
                    kind.append({"type": "market_break" if kind is breaks else "gap", "from": _iso(prev),
                                 "to": _iso(moment), "returns_discarded": len(run_x)})
                    broken = True
                changed = [s for s, b0, b1 in (("ESc1", before[0], es), ("ZNc1", before[1], zn)) if b0[2] != b1[2]]
                if changed:
                    anomalies.append({"type": "roll", "at": _iso(moment), "symbols": changed,
                                      "returns_discarded": len(run_x)})
                    broken = True
                if broken:
                    run_x, run_y = [], []
                else:
                    run_x.append(es[3] / before[0][3] - 1)
                    run_y.append(zn[3] / before[1][3] - 1)
                    dates.update((prev.date().isoformat(), moment.date().isoformat()))
                    longest = max(longest, len(run_x))
            prev = moment
            if len(run_x) >= WINDOW_PAIRS:
                corr, reason = _pearson(run_x[-WINDOW_PAIRS:], run_y[-WINDOW_PAIRS:])
                window = {"start": _iso(moment - WINDOW_PAIRS * BAR), "end": _iso(moment),
                          "pairs": WINDOW_PAIRS, "correlation": corr}
                if reason:
                    window["reason"] = reason
                    anomalies.append({"type": "unavailable_window", "end": _iso(moment), "reason": reason})
                windows.append(window)

    warnings = []
    if excluded:
        warnings.append("%d of %d rows excluded; no value was filled in" % (len(excluded), len(rows)))
    if duplicates:
        warnings.append("%d identical duplicate rows dropped" % duplicates)
    if breaks:
        warnings.append("%d weekend or daily market breaks reset the window (expected, not anomalies)" % len(breaks))
    if unaligned:
        warnings.append("%d valid bars have no counterpart in the other series" % unaligned)
    if windows and windows[-1]["end"] != _iso(common[-1]):
        # The last full window ended before a gap or roll: it is history, not the current value.
        result = {"status": "not available", "reason": "insufficient_sample_since_reset",
                  "detail": "last window ended %s, before the latest aligned bar %s; fewer than %d return pairs since the reset"
                            % (windows[-1]["end"], _iso(common[-1]), WINDOW_PAIRS),
                  "window_pairs": WINDOW_PAIRS, "latest": None, "last_window": windows[-1], "windows": windows}
    elif windows:
        latest = windows[-1]
        ok = latest["correlation"] is not None
        result = {"status": "ok" if ok else "not available", "window_pairs": WINDOW_PAIRS,
                  "latest": latest, "windows": windows}
        if not ok:
            result["reason"] = latest["reason"]
    else:
        result = {"status": "not available", "reason": "insufficient_sample",
                  "detail": "need %d consecutive aligned closes (%d return pairs); longest run has %d returns"
                            % (WINDOW_PAIRS + 1, WINDOW_PAIRS, longest),
                  "window_pairs": WINDOW_PAIRS, "latest": None, "windows": []}
    result["anomalies"] = anomalies
    result["market_breaks"] = breaks
    warnings.append("descriptive short-window correlation; no causal or predictive reading")
    return {"method": METHOD, "version": VERSION, "params": dict(PARAMS),
            "included": sorted(dates), "excluded": excluded, "result": result, "warnings": warnings}


def exit_code(output):
    """0 when every row was used and the latest window is available, else 4.

    Weekends and the daily Globex break are expected: they reset the window and are listed
    in result.market_breaks, not in result.anomalies. An unexpected gap, a roll, an excluded
    row or an unavailable window is an anomaly and exits 4.
    """
    result = output["result"]
    return 0 if result["status"] == "ok" and not output["excluded"] and not result["anomalies"] else 4


def main(argv=None):
    parser = argparse.ArgumentParser(description="ES vs ZN rolling 5m return correlation, offline.")
    parser.add_argument("--offline", action="store_true", required=True,
                        help="compute on --input only; no login, no network")
    parser.add_argument("--input", required=True, help="JSON file: a list of bars, or {\"rows\": [...]}")
    args = parser.parse_args(argv)
    try:
        with open(args.input, encoding="utf-8") as handle:
            data = json.load(handle, parse_float=Decimal)
        output = compute(data["rows"] if isinstance(data, dict) and "rows" in data else data)
    except (OSError, ValueError, ArithmeticError) as error:
        kind = "invalid input" if isinstance(error, (InputError, json.JSONDecodeError, ArithmeticError)) else "cannot read input"
        print("error: %s" % kind, file=sys.stderr)
        return 2
    json.dump(output, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return exit_code(output)


if __name__ == "__main__":
    sys.exit(main())
