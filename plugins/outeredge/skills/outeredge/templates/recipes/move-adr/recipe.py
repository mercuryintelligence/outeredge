#!/usr/bin/env python3
"""Size of a move against the average daily range (ADR), offline.

    move in ADR = return in ticks / ADR in ticks, for 1, 5 and 20 trade dates

Pure and stdlib only: no network, no credentials, no reads other than --input.
    python3 recipe.py --offline --input rows.json
Exit codes: 0 ok, 2 invalid input, 4 insufficient or partial evidence.
Input: a list of daily_stats blocks (full_day or cash) exactly as query_volatility detail returns them:
    [{"symbol": "ESc1", "session_scope": "full_day", "trade_date": "2026-12-24", "complete": true,
      "ret_1d_ticks": 148, "ret_5d_ticks": 971, "ret_20d_ticks": 942, "adr_ticks": 554}]
"""
import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal, InvalidOperation, localcontext

METHOD = "move_in_adr"
VERSION = "1.0.0"
HORIZONS = (1, 5, 20)
# Typical size of a close-to-close move on a price that moves at random, in ADR:
# mean |move| / mean high-low range = sqrt(2/pi) / sqrt(8/pi) = 0.5 for one day, times sqrt(days).
# Full day only: a cash move includes the night, the cash range does not.
TYPICAL = {"1d": "0.5", "5d": "1.1", "20d": "2.2"}
READING = ("ADR is the average high-low range of the 20 completed trade dates before this one, so a 1-day "
           "close-to-close move is usually below 1 ADR, and moves over more days are larger. On a price that moves "
           "at random, the average size is about 0.5 full-day ADR for 1 day, 1.1 for 5 days and 2.2 for 20 days; on "
           "real futures it is often a little larger. These sizes do not apply to cash rows, because a cash move "
           "includes the night and the cash ADR does not. The sign is the direction of the past move, not a forecast.")
PARAMS = {"formula": "ret_ticks / adr_ticks", "horizons_trade_dates": list(HORIZONS),
          "scopes": "a full_day return only with the full_day ADR, a cash return only with the cash ADR"}
_NUMBER = re.compile(r"[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?")
_DAY = re.compile(r"\d{4}-\d{2}-\d{2}")


class InputError(ValueError):
    """The input is not a list of rows (exit 2). Never carries row content."""


def _num(value):
    if value is None or isinstance(value, bool) or not _NUMBER.fullmatch(str(value)):
        return None
    try:
        number = Decimal(str(value))
    except InvalidOperation:
        return None
    return number if abs(number) <= Decimal("1e12") else None


def _day_ok(text):
    try:
        return isinstance(text, str) and bool(_DAY.fullmatch(text)) and bool(date.fromisoformat(text))
    except ValueError:
        return False


def _check(row):
    if not isinstance(row, dict) or not isinstance(row.get("symbol"), str):
        return "malformed_row"
    if row.get("session_scope") not in ("full_day", "cash"):
        return "unknown_session_scope"
    if not _day_ok(row.get("trade_date")):
        return "invalid_date"
    if row.get("complete") is not True:
        return "session_not_complete"
    adr = _num(row.get("adr_ticks"))
    return "missing_adr" if adr is None else "adr_not_positive" if adr <= 0 else None


def _moves(row):
    adr, moves = _num(row["adr_ticks"]), {}
    for days in HORIZONS:
        ticks = _num(row.get("ret_%dd_ticks" % days))
        key = "%dd" % days
        moves[key] = {"status": "not available", "reason": "missing_return"} if ticks is None else {
            "status": "ok", "ticks": format(ticks.normalize() + 0, "f"),
            "move_in_adr": format((ticks / adr).quantize(Decimal("0.01")) + 0, "f"),
            "typical_size": TYPICAL[key] if row["session_scope"] == "full_day" else None}
    return moves


def compute(rows):
    """daily_stats blocks in, method/version/params/included/excluded/result/warnings out."""
    if not isinstance(rows, list):
        raise InputError("rows must be a list of objects")
    rows_in, excluded, warnings = {}, [], []
    with localcontext() as ctx:
        ctx.prec = 28
        for index, row in enumerate(rows):
            reason = _check(row)
            if reason:
                excluded.append({"index": index, "reason": reason})
            else:
                rows_in[index] = {"symbol": row["symbol"], "session_scope": row["session_scope"],
                                  "trade_date": row["trade_date"],
                                  "adr_ticks": format(_num(row["adr_ticks"]).normalize() + 0, "f"), "moves": _moves(row)}
    def same_day(a, b):
        return all(a[key] == b[key] for key in ("symbol", "session_scope", "trade_date"))
    clash = [i for i, a in rows_in.items() if any(same_day(a, b) and a != b for b in rows_in.values())]
    excluded = sorted(excluded + [{"index": i, "reason": "conflicting_duplicate"} for i in clash], key=lambda e: e["index"])
    items = [item for i, item in rows_in.items() if i not in clash]
    if excluded:
        warnings.append("%d of %d rows excluded; no value was filled in" % (len(excluded), len(rows)))
    result = {"status": "ok", "items": items} if items else {"status": "not available", "reason": "no_valid_rows", "items": []}
    result["reading"] = READING
    return {"method": METHOD, "version": VERSION, "params": dict(PARAMS),
            "included": sorted({item["trade_date"] for item in items}), "excluded": excluded,
            "result": result, "warnings": warnings}


def exit_code(output):
    """0 when every row and every horizon gave a value, 4 when evidence is missing or partial."""
    whole = all(move["status"] == "ok" for item in output["result"]["items"] for move in item["moves"].values())
    return 0 if output["result"]["status"] == "ok" and whole and not output["excluded"] else 4


def main(argv=None):
    parser = argparse.ArgumentParser(description="Move divided by the average daily range, offline.")
    parser.add_argument("--offline", action="store_true", required=True,
                        help="compute on --input only; no login, no network")
    parser.add_argument("--input", required=True, help="JSON file: a list of rows, or {\"rows\": [...]}")
    args = parser.parse_args(argv)
    try:
        with open(args.input, encoding="utf-8") as handle:
            data = json.load(handle, parse_float=Decimal)
        output = compute(data["rows"] if isinstance(data, dict) and "rows" in data else data)
    except (OSError, ValueError, ArithmeticError, RecursionError) as error:
        bad = isinstance(error, (InputError, json.JSONDecodeError, ArithmeticError, RecursionError))
        print("error: %s" % ("invalid input" if bad else "cannot read input"), file=sys.stderr)
        return 2
    json.dump(output, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return exit_code(output)


if __name__ == "__main__":
    sys.exit(main())
