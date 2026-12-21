#!/usr/bin/env python3
"""Offline Outeredge usage audit over normalized-v1 JSONL events.

The analyser is local only: it uses Python's standard library, performs no network
or credential access, and never reads chat transcripts. It reads only .jsonl files
under the directory given with --input and the catalogue given with --catalog.
"""

import sys

sys.dont_write_bytecode = True

import argparse
import math
import os
import re
import statistics
import tempfile
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from adapters import normalized_v1 as adapter  # noqa: E402

ADAPTER_NAME = adapter.ADAPTER_NAME
TERMINAL_STATUSES = ("ok", "error", "cancelled", "unknown")
WINDOW_TOKENS = ("today", "7d", "30d", "week", "month")
_TIMEZONE_RE = re.compile(r"^[A-Za-z0-9_+/-]{1,64}$")
_WINDOW_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})/(\d{4}-\d{2}-\d{2})$")

_ERROR_MESSAGES = {
    "invalid-input": "invalid input",
    "input-unavailable": "input cannot be read",
    "input-not-directory": "input is not a directory",
    "symlink-refused": "symlinks are refused",
    "path-outside-input": "path outside input is refused",
    "file-limit-exceeded": "input file limit exceeded",
    "unsupported-file": "unsupported input file type",
    "invalid-catalogue": "invalid catalogue",
    "catalogue-unavailable": "catalogue cannot be read",
    "catalogue-too-large": "catalogue is too large",
}


class UsageError(Exception):
    """A sanitized usage or input error; never carries record content."""

    def __init__(self, message):
        super().__init__(message)
        self.message = message


def load_timezone(name):
    if not isinstance(name, str) or not _TIMEZONE_RE.match(name) or name.startswith("/") or ".." in name:
        raise UsageError("invalid timezone")
    try:
        return ZoneInfo(name)
    except Exception:
        raise UsageError("invalid timezone")


def _local_midnight(day, tz):
    return datetime.combine(day, time(0, 0), tzinfo=tz)


def compute_window(window_spec, tz, now=None):
    """Compute a UTC [start, end) window from local calendar boundaries."""
    if now is None:
        now = datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    now = now.astimezone(timezone.utc)
    local_now = now.astimezone(tz)

    if not isinstance(window_spec, str) or not window_spec:
        raise UsageError("invalid window")

    if window_spec == "today":
        start_local = _local_midnight(local_now.date(), tz)
        end_local = local_now
        end = now
    elif window_spec in ("7d", "30d"):
        days = 7 if window_spec == "7d" else 30
        start_local = _local_midnight(local_now.date() - timedelta(days=days - 1), tz)
        end_local = local_now
        end = now
    elif window_spec == "week":
        monday = local_now.date() - timedelta(days=local_now.weekday())
        start_local = _local_midnight(monday, tz)
        end_local = local_now
        end = now
    elif window_spec == "month":
        start_local = _local_midnight(local_now.date().replace(day=1), tz)
        end_local = local_now
        end = now
    elif window_spec in WINDOW_TOKENS:
        raise UsageError("invalid window")
    else:
        match = _WINDOW_RE.match(window_spec)
        if not match:
            raise UsageError("invalid window")
        try:
            start_date = date.fromisoformat(match.group(1))
            end_date = date.fromisoformat(match.group(2))
        except ValueError:
            raise UsageError("invalid window")
        if start_date > end_date:
            raise UsageError("invalid window")
        start_local = _local_midnight(start_date, tz)
        end_exclusive_date = end_date + timedelta(days=1)
        end_local = _local_midnight(end_exclusive_date, tz)
        end = end_local.astimezone(timezone.utc)

    start = start_local.astimezone(timezone.utc)
    if end < start:
        raise UsageError("invalid window")

    if end == start:
        days_covered = 0
    else:
        last_day = (end - timedelta(microseconds=1)).astimezone(tz).date()
        days_covered = (last_day - start_local.date()).days + 1
        if days_covered < 0:
            days_covered = 0

    return {
        "window": window_spec,
        "timezone": getattr(tz, "key", str(tz)),
        "start": start,
        "end": end,
        "start_local": start_local,
        "end_local": end_local if window_spec not in WINDOW_TOKENS else end.astimezone(tz),
        "days_covered": days_covered,
    }


def _iso_utc(value):
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _new_stats():
    return {
        "attempts": 0,
        "ok": 0,
        "error": 0,
        "cancelled": 0,
        "started": 0,
        "unknown": 0,
        "sessions": set(),
        "days": set(),
        "durations": [],
    }


def _increment(stats, status, session_key, day, duration):
    stats["attempts"] += 1
    if status == "ok":
        stats["ok"] += 1
    elif status == "error":
        stats["error"] += 1
    elif status == "cancelled":
        stats["cancelled"] += 1
    elif status == "started":
        stats["started"] += 1
    else:
        stats["unknown"] += 1
    stats["sessions"].add(session_key)
    stats["days"].add(day)
    if duration is not None:
        stats["durations"].append(duration)


class Aggregate:
    """Collapse events into calls keyed by (source, session, profile, call_id)."""

    def __init__(self, catalog, window, tz):
        self.catalog = catalog
        self.window = window
        self.tz = tz
        self.calls = {}
        self.all_sources = set()
        self.window_sources = set()
        self.valid_in_window = 0
        self.conflicts = 0
        self.unknown_name_calls = 0
        self.observed_entries = set()
        self.profiles = set()
        self.tool_stats = {}
        self.family_stats = {}
        self.finished = False

    def add_event(self, event):
        self.all_sources.add(event["source"])
        at = event["at"]
        if not (self.window["start"] <= at < self.window["end"]):
            return
        self.valid_in_window += 1
        self.window_sources.add(event["source"])
        self.profiles.add(event["profile"])
        key = (event["source"], event["session"], event["profile"], event["call_id"])
        self.calls.setdefault(key, []).append(event)

    def finish(self):
        if self.finished:
            return
        self.finished = True
        for key in sorted(self.calls):
            events = self.calls[key]
            pairs = {(event["server"], event["tool"]) for event in events}
            if len(pairs) != 1:
                self.conflicts += 1
                continue
            server, raw_tool = next(iter(pairs))
            statuses = [event["status"] for event in events]
            terminals = {status for status in statuses if status in TERMINAL_STATUSES}
            if len(terminals) > 1:
                self.conflicts += 1
                continue
            if terminals:
                final_status = next(iter(terminals))
            elif "started" in statuses:
                final_status = "started"
            else:
                final_status = statuses[-1]

            canonical = adapter.catalog_lookup(self.catalog, server, raw_tool)
            if canonical is None:
                category = "unknown-name"
                tool_name = raw_tool
                self.unknown_name_calls += 1
            else:
                category = "observed"
                tool_name = canonical
                self.observed_entries.add((server, tool_name))

            terminal_events = [event for event in events if event["status"] == final_status]
            duration = None
            for event in reversed(terminal_events):
                if event.get("duration_ms") is not None:
                    duration = event["duration_ms"]
                    break
            if duration is None:
                for event in reversed(events):
                    if event.get("duration_ms") is not None:
                        duration = event["duration_ms"]
                        break
            if terminal_events:
                representative_at = max(event["at"] for event in terminal_events)
            else:
                representative_at = max(event["at"] for event in events)

            session_key = (events[0]["profile"], events[0]["session"])
            day = representative_at.astimezone(self.tz).date().isoformat()

            stats_key = (server, tool_name, category)
            stats = self.tool_stats.setdefault(stats_key, _new_stats())
            _increment(stats, final_status, session_key, day, duration)

            family = self.catalog["families"].get(tool_name) if category == "observed" else None
            if family:
                family_key = (server, family)
                family_stats = self.family_stats.setdefault(family_key, _new_stats())
                _increment(family_stats, final_status, session_key, day, duration)

    def catalog_summary(self):
        self.finish()
        catalog_tools = set(self.catalog["tools"])
        catalog_server = self.catalog["server"]
        observed_in_catalog = {
            tool for (server, tool) in self.observed_entries if server == catalog_server
        }
        unobserved = sorted(catalog_tools - observed_in_catalog)
        profile = self.catalog["profile"]
        profile_matches = profile is None or not self.profiles or profile in self.profiles
        if profile_matches:
            available_no_events = unobserved
            access_unconfirmed = []
        else:
            available_no_events = []
            access_unconfirmed = unobserved
        unknown_names = sorted(
            {(server, tool) for (server, tool, category) in self.tool_stats if category == "unknown-name"}
        )
        return {
            "observed": sorted((catalog_server, tool) for tool in observed_in_catalog),
            "available_no_events": available_no_events,
            "access_unconfirmed": access_unconfirmed,
            "unknown_names": unknown_names,
        }


def _median_text(durations):
    if not durations:
        return "-"
    value = statistics.median(durations)
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float) and math.isfinite(value) and value.is_integer():
        return str(int(value))
    return f"{value:.1f}"


def _table(header, rows):
    text_rows = [[str(cell) for cell in header]] + [[str(cell) for cell in row] for row in rows]
    numeric_columns = set()
    for index in range(len(header)):
        if all(re.match(r"^-?\d+(\.\d+)?$|^-$", row[index]) for row in text_rows[1:]):
            numeric_columns.add(index)
    widths = [max(len(row[index]) for row in text_rows) for index in range(len(header))]
    lines = []
    for row_index, row in enumerate(text_rows):
        cells = []
        for index, cell in enumerate(row):
            if index in numeric_columns and row_index > 0:
                cells.append(cell.rjust(widths[index]))
            else:
                cells.append(cell.ljust(widths[index]))
        lines.append("  ".join(cells).rstrip())
        if row_index == 0:
            lines.append("  ".join("-" * width for width in widths))
    return lines


def render_report(window, catalog, scan_stats, agg):
    summary = agg.catalog_summary()
    incomplete = bool(scan_stats["discarded"] or scan_stats["oversized"] or scan_stats["capped"])
    source_status = "incomplete-source" if incomplete else "complete"

    total = _new_stats()
    for stats in agg.tool_stats.values():
        total["attempts"] += stats["attempts"]
        total["ok"] += stats["ok"]
        total["error"] += stats["error"]
        total["cancelled"] += stats["cancelled"]
        total["started"] += stats["started"]
        total["unknown"] += stats["unknown"]

    lines = [
        "Outeredge local usage audit (offline)",
        f"Window: {window['window']}",
        f"Period (UTC, end exclusive): {_iso_utc(window['start'])} .. {_iso_utc(window['end'])}",
        f"Timezone: {window['timezone']}",
        f"Days covered: {window['days_covered']}",
        f"Adapter: {ADAPTER_NAME}",
        "Catalogue: server={} profile={} tools={} complete={}".format(
            catalog["server"],
            catalog["profile"] if catalog["profile"] is not None else "-",
            len(catalog["tools"]),
            "true" if catalog["complete"] else "false",
        ),
        "Catalogue categories: observed={} available-no-events={} access-unconfirmed={} unknown-name={}".format(
            len(summary["observed"]),
            len(summary["available_no_events"]),
            len(summary["access_unconfirmed"]),
            len(summary["unknown_names"]),
        ),
        "Sources: {} files={} records={} valid={} in-window={} discarded={} oversized={} invalid={}".format(
            len(agg.all_sources),
            scan_stats["files"],
            scan_stats["records"],
            scan_stats["valid"],
            agg.valid_in_window,
            scan_stats["discarded"],
            scan_stats["oversized"],
            scan_stats["invalid"],
        ),
        f"Source coverage: {source_status}",
        "Calls: attempts={} ok={} error={} cancelled={} started={} unknown={} conflicts={}".format(
            total["attempts"],
            total["ok"],
            total["error"],
            total["cancelled"],
            total["started"],
            total["unknown"],
            agg.conflicts,
        ),
        f"Unknown-name calls: {agg.unknown_name_calls}",
        "",
    ]

    header = [
        "server",
        "tool",
        "category",
        "attempts",
        "ok",
        "error",
        "cancelled",
        "started",
        "unknown",
        "sessions",
        "days",
        "median_ms",
    ]
    rows = []
    for (server, tool, category), stats in sorted(agg.tool_stats.items()):
        rows.append(
            [
                server,
                tool,
                category,
                stats["attempts"],
                stats["ok"],
                stats["error"],
                stats["cancelled"],
                stats["started"],
                stats["unknown"],
                len(stats["sessions"]),
                len(stats["days"]),
                _median_text(stats["durations"]),
            ]
        )
    lines.append("Tool usage (server + exact name):")
    if rows:
        lines.extend(_table(header, rows))
    else:
        lines.append("  none")

    if agg.family_stats:
        lines.append("")
        lines.append("Family usage (declared aliases only):")
        family_header = [
            "server",
            "family",
            "attempts",
            "ok",
            "error",
            "cancelled",
            "started",
            "unknown",
            "sessions",
            "days",
            "median_ms",
        ]
        family_rows = []
        for (server, family), stats in sorted(agg.family_stats.items()):
            family_rows.append(
                [
                    server,
                    family,
                    stats["attempts"],
                    stats["ok"],
                    stats["error"],
                    stats["cancelled"],
                    stats["started"],
                    stats["unknown"],
                    len(stats["sessions"]),
                    len(stats["days"]),
                    _median_text(stats["durations"]),
                ]
            )
        lines.extend(_table(family_header, family_rows))

    def names(items):
        if not items:
            return "none"
        return ", ".join(items)

    lines.extend(
        [
            "",
            "Observed tools: " + names([f"{server}/{tool}" for server, tool in summary["observed"]]),
            "Available-no-events: " + names(summary["available_no_events"]),
            "Access-unconfirmed: " + names(summary["access_unconfirmed"]),
            "Unknown-name tools: "
            + names([f"{server}/{tool}" for server, tool in summary["unknown_names"]]),
            "",
        ]
    )
    return "\n".join(lines)


def write_report(path, text):
    if isinstance(path, os.PathLike):
        path = os.fspath(path)
    if not isinstance(path, str) or not path:
        raise UsageError("invalid report path")
    if os.path.islink(path):
        raise UsageError("report path is a symlink")
    parent = os.path.dirname(os.path.abspath(path)) or "."
    if not os.path.isdir(parent):
        raise UsageError("report path unavailable")
    temp_name = None
    try:
        descriptor, temp_name = tempfile.mkstemp(prefix=".audit-", dir=parent)
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        os.replace(temp_name, path)
        temp_name = None
    except OSError:
        raise UsageError("report path unavailable")
    finally:
        if temp_name is not None:
            try:
                os.unlink(temp_name)
            except OSError:
                pass


def build_parser():
    parser = argparse.ArgumentParser(
        prog="usage.py",
        description="Offline Outeredge usage audit over normalized-v1 JSONL events.",
    )
    parser.add_argument("--input", required=True, help="directory containing normalized-v1 .jsonl files")
    parser.add_argument("--adapter", required=True, help="event adapter (normalized-v1)")
    parser.add_argument("--catalog", required=True, help="local catalogue snapshot JSON file")
    parser.add_argument(
        "--window",
        required=True,
        help="today | 7d | 30d | week | month | YYYY-MM-DD/YYYY-MM-DD (local dates, end inclusive)",
    )
    parser.add_argument("--timezone", required=True, help="IANA time zone, for example Europe/Rome")
    parser.add_argument("--offline", action="store_true", help="assert offline mode; no network is used")
    parser.add_argument("--report", metavar="PATH", help="also write the report to PATH")
    return parser


def run(args, now=None):
    if args.adapter != ADAPTER_NAME:
        raise UsageError("unsupported adapter")
    tz = load_timezone(args.timezone)
    window = compute_window(args.window, tz, now=now)
    catalog = adapter.load_catalog(args.catalog)
    agg = Aggregate(catalog, window, tz)
    _, scan_stats = adapter.scan_input(args.input, on_event=agg.add_event)
    report = render_report(window, catalog, scan_stats, agg)
    if args.report:
        write_report(args.report, report)
    return report


def main(argv=None):
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 2
    try:
        report = run(args)
    except adapter.AdapterError as exc:
        message = _ERROR_MESSAGES.get(exc.code, "input error")
        sys.stderr.write(f"error: {message}\n")
        return 2
    except UsageError as exc:
        sys.stderr.write(f"error: {exc.message}\n")
        return 2
    except Exception:
        sys.stderr.write("error: audit failed\n")
        return 2
    sys.stdout.write(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
