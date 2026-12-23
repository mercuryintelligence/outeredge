#!/usr/bin/env python3
"""SOFR minus IORB spread, offline, on normalised rows (spec 10.2).

Pure and stdlib only: no network, no credentials, no reads other than --input.
    python3 recipe.py --offline --input rows.json
Exit codes: 0 ok, 2 invalid input, 4 insufficient or partial evidence.
"""
import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal, InvalidOperation, localcontext

METHOD = "sofr_iorb_spread_bp"
VERSION = "1.0.0"
PARAMS = {
    "sign": "SOFR minus IORB",
    "input_unit": "percent",
    "output_unit": "bp",
    "bp_per_percentage_point": 100,
    "pairing": "same date only",
    "status_required": "ok",
    "order": "ascending by date",
    "gap_fill": "none",
    "rate_range_percent": [-50, 100],
}

_DAY = re.compile(r"\d{4}-\d{2}-\d{2}")
_NUMBER = re.compile(r"[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?")
RATE_MIN, RATE_MAX = Decimal(-50), Decimal(100)  # plausible percent range for a policy or repo rate


class InputError(ValueError):
    """The input is not a list of rows (exit 2). Never carries row content."""


def _num(value):
    """Decimal from a number or a strictly formatted numeric string; None otherwise.

    No underscores, spaces, NaN or Infinity: Decimal alone would accept "4_17" as 417.
    """
    if value is None or isinstance(value, bool):
        return None
    text = str(value)
    if not _NUMBER.fullmatch(text):
        return None
    try:
        return Decimal(text)
    except InvalidOperation:
        return None


def _fmt(value):
    return "0" if value == 0 else format(value.normalize(), "f")


def _day(text):
    if not isinstance(text, str):
        return None
    try:
        return date.fromisoformat(text).isoformat() if _DAY.fullmatch(text) else None  # YYYY-MM-DD only
    except ValueError:
        return None


def _check(row):
    """Return (date, (sofr, iorb), None) for a usable row, else (date_or_None, None, reason)."""
    if not isinstance(row, dict):
        return None, None, "malformed_row"
    if row.get("unit") != "percent":
        return None, None, "unit_not_percent"
    if row.get("status") != "ok":
        return None, None, "status_not_ok"
    sofr_date, iorb_date = row.get("sofr_date"), row.get("iorb_date")
    if not sofr_date or not iorb_date:
        return None, None, "missing_date"
    day = _day(sofr_date)
    if day is None or _day(iorb_date) is None:
        return None, None, "invalid_date"
    if day != _day(iorb_date):
        return day, None, "date_mismatch"
    if row.get("sofr") is None or row.get("iorb") is None:
        return day, None, "missing_value"
    sofr, iorb = _num(row["sofr"]), _num(row["iorb"])
    if sofr is None or iorb is None:
        return day, None, "invalid_number"
    if not (RATE_MIN <= sofr <= RATE_MAX and RATE_MIN <= iorb <= RATE_MAX):
        return day, None, "rate_out_of_range"
    return day, (sofr, iorb), None


def compute(rows):
    """Normalised rows in, method/version/params/included/excluded/result/warnings out."""
    if not isinstance(rows, list):
        raise InputError("rows must be a list of objects")
    excluded, by_date = [], {}
    with localcontext() as ctx:
        ctx.prec = 28
        for index, row in enumerate(rows):
            day, legs, reason = _check(row)
            if reason:
                item = {"index": index, "reason": reason}
                if day:
                    item["date"] = day
                excluded.append(item)
            else:
                by_date.setdefault(day, []).append((index, legs))
        series, duplicates = _series(by_date, excluded)
    excluded.sort(key=lambda item: item["index"])
    warnings = []
    if excluded:
        warnings.append("%d of %d rows excluded; no value was filled in" % (len(excluded), len(rows)))
    if duplicates:
        warnings.append("%d identical duplicate rows dropped" % duplicates)
    if series:
        result = {"status": "ok", "unit": "bp", "sign": PARAMS["sign"], "count": len(series),
                  "latest": series[-1], "series": series}
    else:
        result = {"status": "not available", "reason": "no_valid_pairs", "unit": "bp",
                  "sign": PARAMS["sign"], "count": 0, "latest": None, "series": []}
    return {"method": METHOD, "version": VERSION, "params": dict(PARAMS),
            "included": [item["date"] for item in series], "excluded": excluded,
            "result": result, "warnings": warnings}


def _series(by_date, excluded):
    series, duplicates = [], 0
    for day in sorted(by_date):
        entries = by_date[day]
        if len({legs for _, legs in entries}) > 1:  # compare the inputs, not the spread
            excluded.extend({"index": i, "date": day, "reason": "conflicting_duplicate"} for i, _ in entries)
            continue
        duplicates += len(entries) - 1
        sofr, iorb = entries[0][1]
        series.append({"date": day, "spread_bp": _fmt((sofr - iorb) * Decimal(100))})
    return series, duplicates


def exit_code(output):
    """0 when every row was used, 4 when evidence is missing or partial."""
    return 0 if output["result"]["status"] == "ok" and not output["excluded"] else 4


def main(argv=None):
    parser = argparse.ArgumentParser(description="SOFR minus IORB spread in bp, offline.")
    parser.add_argument("--offline", action="store_true", required=True,
                        help="compute on --input only; no login, no network")
    parser.add_argument("--input", required=True, help="JSON file: a list of rows, or {\"rows\": [...]}")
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
