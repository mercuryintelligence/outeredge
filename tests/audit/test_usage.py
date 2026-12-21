import ast
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "plugins" / "outeredge" / "skills" / "outeredge"
AUDIT_DIR = SKILL / "scripts" / "audit"
USAGE_PATH = AUDIT_DIR / "usage.py"
FIXTURES = Path(__file__).resolve().parent / "fixtures"
PLANTED_SECRET = "PLANTED_SECRET_AUDIT_7f3c9a"

if str(AUDIT_DIR) not in sys.path:
    sys.path.insert(0, str(AUDIT_DIR))

import usage  # noqa: E402
from adapters import normalized_v1  # noqa: E402


def write_text(directory, name, content):
    path = Path(directory) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def event(**overrides):
    base = {
        "v": 1,
        "source": "local-01",
        "profile": "profile-a",
        "session": "s3",
        "call_id": "c1",
        "at": "2026-12-21T09:00:00Z",
        "server": "outeredge",
        "tool": "query_market",
        "status": "ok",
    }
    base.update(overrides)
    return base


def write_events(directory, records):
    lines = []
    for record in records:
        if isinstance(record, str):
            lines.append(record)
        else:
            lines.append(json.dumps(record, separators=(",", ":")))
    return write_text(directory, "events.jsonl", "\n".join(lines) + "\n")


def write_catalog(directory, **overrides):
    data = {
        "v": 1,
        "server": "outeredge",
        "profile": "profile-a",
        "complete": True,
        "tools": ["query_market", "query_volatility"],
    }
    data.update(overrides)
    path = Path(directory) / "catalog.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def run_cli(args, timeout=30):
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return subprocess.run(
        [sys.executable, str(USAGE_PATH)] + list(args),
        cwd=str(ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def run_analysis(input_dir, catalog_path, window="2026-12-20/2026-12-22", tz="UTC"):
    args = SimpleNamespace(
        input=str(input_dir),
        adapter="normalized-v1",
        catalog=str(catalog_path),
        window=window,
        timezone=tz,
        offline=True,
        report=None,
    )
    return usage.run(args, now=datetime(2026, 12, 21, 12, 0, tzinfo=timezone.utc))


class TestWindowsAndTime(unittest.TestCase):
    def setUp(self):
        self.rome = usage.load_timezone("Europe/Rome")
        self.now = datetime(2026, 12, 21, 10, 30, tzinfo=timezone.utc)

    def test_calendar_windows_in_local_time_end_exclusive(self):
        today = usage.compute_window("today", self.rome, self.now)
        self.assertEqual(today["start"], datetime(2026, 12, 20, 23, 0, tzinfo=timezone.utc))
        self.assertEqual(today["end"], self.now)
        self.assertEqual(today["days_covered"], 1)

        week7 = usage.compute_window("7d", self.rome, self.now)
        self.assertEqual(week7["start"], datetime(2026, 12, 14, 23, 0, tzinfo=timezone.utc))
        self.assertEqual(week7["days_covered"], 7)

        month30 = usage.compute_window("30d", self.rome, self.now)
        self.assertEqual(month30["start"], datetime(2026, 11, 21, 23, 0, tzinfo=timezone.utc))
        self.assertEqual(month30["days_covered"], 30)

        local_date = self.now.astimezone(self.rome).date()
        monday = local_date - timedelta(days=local_date.weekday())
        week = usage.compute_window("week", self.rome, self.now)
        self.assertEqual(
            week["start"], datetime.combine(monday, datetime.min.time(), tzinfo=self.rome).astimezone(timezone.utc)
        )
        self.assertEqual(week["days_covered"], (local_date - monday).days + 1)

        month = usage.compute_window("month", self.rome, self.now)
        self.assertEqual(month["start"], datetime(2026, 11, 30, 23, 0, tzinfo=timezone.utc))
        self.assertEqual(month["days_covered"], 21)

    def test_explicit_window_uses_local_dates_and_exclusive_end(self):
        window = usage.compute_window("2026-12-20/2026-12-22", self.rome, self.now)
        self.assertEqual(window["start"], datetime(2026, 12, 19, 23, 0, tzinfo=timezone.utc))
        self.assertEqual(window["end"], datetime(2026, 12, 22, 23, 0, tzinfo=timezone.utc))
        self.assertEqual(window["days_covered"], 3)
        with self.assertRaises(usage.UsageError):
            usage.compute_window("2026-12-22/2026-12-20", self.rome, self.now)
        with self.assertRaises(usage.UsageError):
            usage.compute_window("2026-13-01/2026-12-20", self.rome, self.now)
        with self.assertRaises(usage.UsageError):
            usage.compute_window("nonsense", self.rome, self.now)

    def test_dst_boundary_is_computed_in_utc(self):
        window = usage.compute_window("2026-03-28/2026-03-29", self.rome, self.now)
        self.assertEqual(window["start"], datetime(2026, 3, 27, 23, 0, tzinfo=timezone.utc))
        self.assertEqual(window["end"], datetime(2026, 3, 29, 22, 0, tzinfo=timezone.utc))
        self.assertEqual((window["end"] - window["start"]) // timedelta(hours=1), 47)
        self.assertEqual(window["days_covered"], 2)

    def test_timezone_validation(self):
        self.assertEqual(usage.load_timezone("UTC").key, "UTC")
        for bad in ("", "../etc/passwd", "/etc/passwd", "Mars/Olympus", "Europe/Rome "):
            with self.assertRaises(usage.UsageError):
                usage.load_timezone(bad)


class TestAdapterAndCatalogue(unittest.TestCase):
    def test_parse_event_whitelists_fields_and_drops_private_content(self):
        raw = json.dumps(
            event(prompt="free text", arguments={"path": "/private/file"}, path="/private/file")
        ).encode("utf-8")
        parsed = normalized_v1.parse_record_bytes(raw)
        self.assertEqual(parsed["tool"], "query_market")
        self.assertEqual(parsed["status"], "ok")
        self.assertIsNone(parsed["duration_ms"])
        self.assertEqual(
            set(parsed),
            {"v", "source", "profile", "session", "call_id", "at", "server", "tool", "status", "duration_ms"},
        )
        self.assertNotIn("free text", repr(parsed))
        self.assertNotIn("/private/file", repr(parsed))

    def test_parse_rejects_bad_records_without_echoing_content(self):
        cases = [
            {"v": 2},
            {"status": "running"},
            {"at": "2026-12-21T09:00:00"},
            {"duration_ms": -1},
            {"duration_ms": True},
            {"tool": "has space " + PLANTED_SECRET},
            "not-an-object",
        ]
        for overrides in cases:
            obj = event() if not isinstance(overrides, dict) else event(**overrides)
            raw = json.dumps(obj).encode("utf-8") if not isinstance(overrides, str) else overrides.encode("utf-8")
            with self.subTest(case=overrides):
                with self.assertRaises(normalized_v1.RecordError) as ctx:
                    normalized_v1.parse_record_bytes(raw)
                self.assertNotIn(PLANTED_SECRET, str(ctx.exception))
        with self.assertRaises(normalized_v1.RecordError):
            normalized_v1.parse_record_bytes(b'{"prompt":"' + PLANTED_SECRET.encode() + b'"')

    def test_catalog_prefix_alias_and_exact_name_identity(self):
        catalog = normalized_v1.load_catalog(FIXTURES / "catalog.json")
        self.assertEqual(catalog["server"], "outeredge")
        self.assertEqual(catalog["tools"], ["query_liquidity", "query_market", "query_options", "query_volatility"])
        self.assertEqual(normalized_v1.catalog_lookup(catalog, "outeredge", "query_market"), "query_market")
        self.assertEqual(normalized_v1.catalog_lookup(catalog, "outeredge", "mcp__outeredge__query_market"), "query_market")
        self.assertEqual(normalized_v1.catalog_lookup(catalog, "outeredge", "mkt"), "query_market")
        self.assertIsNone(normalized_v1.catalog_lookup(catalog, "outeredge", "query_market_extra"))
        self.assertIsNone(normalized_v1.catalog_lookup(catalog, "outeredge", "market"))
        self.assertIsNone(normalized_v1.catalog_lookup(catalog, "other-server", "query_market"))
        self.assertEqual(catalog["families"]["query_market"], "market")

    def test_a05_connector_fixtures_no_double_counting(self):
        first = normalized_v1.load_catalog(FIXTURES / "connectors" / "mcp__outeredge__.json")
        second = normalized_v1.load_catalog(FIXTURES / "connectors" / "mcp__codex_apps__outer_edge_.json")
        self.assertEqual(len(first["tools"]), 40)
        self.assertEqual(len(second["tools"]), 54)
        diff = normalized_v1.compare_catalogs(first, second)
        self.assertEqual(diff["counts"], {"a": 40, "b": 54, "common": 33, "only_a": 7, "only_b": 21, "union": 61})
        self.assertIn("query_liquidity", diff["common"])
        self.assertIn("get_fed_liquidity_latest", diff["only_b"])
        self.assertEqual(len(diff["common"]) + len(diff["only_a"]), 40)
        self.assertEqual(len(diff["common"]) + len(diff["only_b"]), 54)
        self.assertEqual(len(set(diff["common"]) | set(diff["only_a"]) | set(diff["only_b"])), 61)

    def test_catalog_rejects_symlink_bad_prefix_and_unknown_alias(self):
        with tempfile.TemporaryDirectory() as tmp:
            real = write_catalog(tmp)
            link = Path(tmp) / "link.json"
            link.symlink_to(real)
            with self.assertRaises(normalized_v1.AdapterError) as ctx:
                normalized_v1.load_catalog(str(link))
            self.assertEqual(ctx.exception.code, "symlink-refused")

            bad = write_catalog(tmp, tools=["not a valid name with spaces"])
            with self.assertRaises(normalized_v1.AdapterError) as ctx:
                normalized_v1.load_catalog(str(bad))
            self.assertEqual(ctx.exception.code, "invalid-catalogue")

            bad_alias = write_catalog(tmp, aliases={"alias": "missing_tool"})
            with self.assertRaises(normalized_v1.AdapterError):
                normalized_v1.load_catalog(str(bad_alias))


class TestAggregation(unittest.TestCase):
    def test_a02_start_completion_retry_unknown_and_corrupt(self):
        with tempfile.TemporaryDirectory() as tmp:
            records = [
                event(call_id="c1", tool="query_market", status="started"),
                event(call_id="c1", tool="query_market", status="ok", duration_ms=100),
                event(call_id="c2", tool="query_market", status="started", at="2026-12-21T09:01:00Z"),
                event(call_id="c2", tool="query_market", status="error", duration_ms=50, at="2026-12-21T09:01:01Z"),
                event(call_id="c3", tool="unknown_tool", status="ok", at="2026-12-21T09:02:00Z"),
                '{"v":1,"prompt":"' + PLANTED_SECRET + '"',
            ]
            write_events(tmp, records)
            catalog = write_catalog(tmp, tools=["query_market", "query_volatility"])
            report = run_analysis(tmp, catalog)
            self.assertIn("Period (UTC, end exclusive): 2026-12-20T00:00:00Z .. 2026-12-23T00:00:00Z", report)
            self.assertIn("Timezone: UTC", report)
            self.assertIn("Days covered: 3", report)
            self.assertIn("Calls: attempts=3 ok=2 error=1 cancelled=0 started=0 unknown=0 conflicts=0", report)
            self.assertIn("Unknown-name calls: 1", report)
            self.assertIn("discarded=1", report)
            self.assertIn("Source coverage: incomplete-source", report)
            self.assertIn("Catalogue categories: observed=1 available-no-events=1 access-unconfirmed=0 unknown-name=1", report)
            self.assertIn("query_market", report)
            self.assertRegex(report, r"query_market\s+observed\s+2\s+1\s+1")
            self.assertNotIn(PLANTED_SECRET, report)

    def test_a03_two_servers_alias_partial_profile_and_categories(self):
        with tempfile.TemporaryDirectory() as tmp:
            records = [
                event(call_id="c1", profile="profile-b", server="other-server", tool="query_market", status="ok"),
                event(call_id="c2", profile="profile-b", server="outeredge", tool="mkt", status="ok"),
            ]
            write_events(tmp, records)
            catalog = write_catalog(
                tmp,
                profile="profile-a",
                tools=["query_market", "query_liquidity"],
                aliases={"mkt": "query_market"},
            )
            report = run_analysis(tmp, catalog)
            self.assertIn("Catalogue: server=outeredge profile=profile-a tools=2 complete=true", report)
            self.assertIn("Catalogue categories: observed=1 available-no-events=0 access-unconfirmed=1 unknown-name=1", report)
            self.assertIn("other-server", report)
            self.assertIn("unknown-name", report)
            self.assertIn("Access-unconfirmed: query_liquidity", report)
            self.assertIn("Available-no-events: none", report)
            self.assertIn("Unknown-name tools: other-server/query_market", report)

    def test_conflicts_isolated_and_duplicate_progress_events_collapse(self):
        with tempfile.TemporaryDirectory() as tmp:
            records = [
                event(call_id="c1", status="started"),
                event(call_id="c1", status="started"),
                event(call_id="c1", status="ok", duration_ms=10),
                event(call_id="c1", status="ok", duration_ms=10),
                event(call_id="c2", status="ok", at="2026-12-21T09:05:00Z"),
                event(call_id="c2", status="error", at="2026-12-21T09:05:01Z"),
                event(call_id="c3", tool="query_market", status="ok"),
                event(call_id="c3", tool="query_volatility", status="ok"),
            ]
            write_events(tmp, records)
            catalog = write_catalog(tmp)
            report = run_analysis(tmp, catalog)
            self.assertIn("Calls: attempts=1 ok=1 error=0 cancelled=0 started=0 unknown=0 conflicts=2", report)
            self.assertIn("Unknown-name calls: 0", report)

    def test_median_duration_and_distinct_days_and_sessions(self):
        with tempfile.TemporaryDirectory() as tmp:
            records = [
                event(call_id="c1", session="s1", status="ok", duration_ms=100, at="2026-12-20T10:00:00Z"),
                event(call_id="c2", session="s1", status="ok", duration_ms=300, at="2026-12-20T11:00:00Z"),
                event(call_id="c3", session="s2", status="error", duration_ms=200, at="2026-12-21T11:00:00Z"),
            ]
            write_events(tmp, records)
            catalog = write_catalog(tmp)
            report = run_analysis(tmp, catalog)
            query_line = [line for line in report.splitlines() if line.startswith("outeredge") and "query_market" in line][0]
            self.assertRegex(query_line, r"observed\s+3\s+2\s+1\s+0\s+0\s+0\s+2\s+2\s+200")

    def test_family_table_only_for_declared_families(self):
        with tempfile.TemporaryDirectory() as tmp:
            write_events(tmp, [event(call_id="c1", status="ok", duration_ms=12)])
            catalog = write_catalog(tmp, families={"query_market": "market"})
            report = run_analysis(tmp, catalog)
            self.assertIn("Family usage (declared aliases only):", report)
            self.assertIn("market", report)
            catalog2 = write_catalog(tmp)
            self.assertNotIn("Family usage (declared aliases only):", run_analysis(tmp, catalog2))


class TestCliPrivacyAndLimits(unittest.TestCase):
    def test_cli_default_stdout_no_report_file_and_no_secret_leak(self):
        with tempfile.TemporaryDirectory() as tmp:
            input_dir = Path(tmp) / "events"
            shutil.copytree(FIXTURES / "events", input_dir)
            catalog_path = Path(tmp) / "catalog.json"
            shutil.copy(FIXTURES / "catalog.json", catalog_path)
            report_path = Path(tmp) / "report.txt"

            result = run_cli(
                [
                    "--input", str(input_dir),
                    "--adapter", "normalized-v1",
                    "--catalog", str(catalog_path),
                    "--window", "2026-12-20/2026-12-22",
                    "--timezone", "UTC",
                    "--offline",
                ]
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            output = result.stdout + result.stderr
            self.assertIn("Calls: attempts=4 ok=3 error=1 cancelled=0 started=0 unknown=0 conflicts=0", output)
            self.assertIn("Unknown-name calls: 1", output)
            self.assertIn("discarded=1 oversized=0 invalid=1", output)
            self.assertIn("Source coverage: incomplete-source", output)
            self.assertIn("Catalogue categories: observed=2 available-no-events=2 access-unconfirmed=0 unknown-name=1", output)
            self.assertIn("median_ms", output)
            self.assertFalse(report_path.exists())
            for forbidden in (PLANTED_SECRET, "/private/", "report.txt"):
                self.assertNotIn(forbidden, output)

            result2 = run_cli(
                [
                    "--input", str(input_dir),
                    "--adapter", "normalized-v1",
                    "--catalog", str(catalog_path),
                    "--window", "2026-12-20/2026-12-22",
                    "--timezone", "UTC",
                    "--offline",
                    "--report", str(report_path),
                ]
            )
            self.assertEqual(result2.returncode, 0, result2.stderr)
            self.assertTrue(report_path.exists())
            report_text = report_path.read_text(encoding="utf-8")
            self.assertEqual(report_text, result2.stdout)
            for forbidden in (PLANTED_SECRET, "/private/", "report.txt"):
                self.assertNotIn(forbidden, report_text)

    def test_cli_ignores_non_jsonl_and_never_reads_other_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            input_dir = Path(tmp) / "events"
            input_dir.mkdir()
            write_text(input_dir, "chat.txt", "PLANTED_SECRET_AUDIT_7f3c9a free transcript text\n")
            write_events(input_dir, [event(call_id="c1", status="ok")])
            catalog = write_catalog(tmp)
            result = run_cli(
                [
                    "--input", str(input_dir),
                    "--adapter", "normalized-v1",
                    "--catalog", str(catalog),
                    "--window", "2026-12-20/2026-12-22",
                    "--timezone", "UTC",
                    "--offline",
                ]
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("files=1", result.stdout)
            self.assertNotIn(PLANTED_SECRET, result.stdout + result.stderr)

    def test_cli_refuses_symlinks_and_outside_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            outside = write_text(tmp, "outside.jsonl", json.dumps(event(call_id="outside")) + "\n")
            input_dir = Path(tmp) / "events"
            input_dir.mkdir()
            (input_dir / "link.jsonl").symlink_to(outside)
            catalog = write_catalog(tmp)
            result = run_cli(
                [
                    "--input", str(input_dir),
                    "--adapter", "normalized-v1",
                    "--catalog", str(catalog),
                    "--window", "2026-12-20/2026-12-22",
                    "--timezone", "UTC",
                    "--offline",
                ]
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("symlinks are refused", result.stderr)
            self.assertEqual(result.stdout, "")
            self.assertNotIn(PLANTED_SECRET, result.stdout + result.stderr)

            real_dir = Path(tmp) / "real_events"
            real_dir.mkdir()
            dir_link = Path(tmp) / "events_link"
            dir_link.symlink_to(real_dir)
            result2 = run_cli(
                [
                    "--input", str(dir_link),
                    "--adapter", "normalized-v1",
                    "--catalog", str(catalog),
                    "--window", "2026-12-20/2026-12-22",
                    "--timezone", "UTC",
                    "--offline",
                ]
            )
            self.assertEqual(result2.returncode, 2)
            self.assertIn("symlinks are refused", result2.stderr)

            catalog_link = Path(tmp) / "catalog_link.json"
            catalog_link.symlink_to(catalog)
            result3 = run_cli(
                [
                    "--input", str(real_dir),
                    "--adapter", "normalized-v1",
                    "--catalog", str(catalog_link),
                    "--window", "2026-12-20/2026-12-22",
                    "--timezone", "UTC",
                    "--offline",
                ]
            )
            self.assertEqual(result3.returncode, 2)
            self.assertIn("symlinks are refused", result3.stderr)

    def test_cli_refuses_missing_input_and_bad_arguments(self):
        with tempfile.TemporaryDirectory() as tmp:
            catalog = write_catalog(tmp)
            missing = Path(tmp) / "missing"
            for extra, expected in (
                (["--input", str(missing)], "input cannot be read"),
                (["--timezone", "Bad/Zone"], "invalid timezone"),
                (["--window", "bogus"], "invalid window"),
                (["--adapter", "other"], "unsupported adapter"),
            ):
                args = [
                    "--input", str(tmp),
                    "--adapter", "normalized-v1",
                    "--catalog", str(catalog),
                    "--window", "2026-12-20/2026-12-22",
                    "--timezone", "UTC",
                    "--offline",
                ]
                # Replace the flag under test when provided.
                key = extra[0]
                if key in args:
                    index = args.index(key)
                    args[index + 1] = extra[1]
                else:
                    args.extend(extra)
                result = run_cli(args)
                self.assertEqual(result.returncode, 2, (extra, result.stdout, result.stderr))
                self.assertIn("error:", result.stderr)
                self.assertIn(expected, result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                self.assertNotIn(PLANTED_SECRET, result.stderr)

    def test_cli_discards_oversized_record_without_leaking_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            input_dir = Path(tmp) / "events"
            input_dir.mkdir()
            oversized = json.dumps(event(call_id="huge", prompt=PLANTED_SECRET + "X" * (normalized_v1.MAX_RECORD_BYTES + 100)))
            write_text(input_dir, "events.jsonl", json.dumps(event(call_id="c1", status="ok")) + "\n" + oversized + "\n")
            catalog = write_catalog(tmp)
            result = run_cli(
                [
                    "--input", str(input_dir),
                    "--adapter", "normalized-v1",
                    "--catalog", str(catalog),
                    "--window", "2026-12-20/2026-12-22",
                    "--timezone", "UTC",
                    "--offline",
                ]
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("discarded=1 oversized=1", result.stdout)
            self.assertIn("Source coverage: incomplete-source", result.stdout)
            self.assertIn("Calls: attempts=1 ok=1", result.stdout)
            self.assertNotIn(PLANTED_SECRET, result.stdout + result.stderr)

    def test_file_count_cap_refuses_before_reading_beyond_limit(self):
        with tempfile.TemporaryDirectory() as tmp:
            for index in range(3):
                write_text(tmp, f"e{index}.jsonl", json.dumps(event(call_id=f"c{index}")) + "\n")
            with mock.patch.object(normalized_v1, "MAX_FILES", 2):
                with self.assertRaises(normalized_v1.AdapterError) as ctx:
                    normalized_v1.scan_input(tmp)
            self.assertEqual(ctx.exception.code, "file-limit-exceeded")

    def test_analyser_imports_no_network_modules(self):
        forbidden = {"socket", "ssl", "http", "urllib", "requests", "httpx", "ftplib", "smtplib"}
        for path in (USAGE_PATH, AUDIT_DIR / "adapters" / "normalized_v1.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            imported = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    imported.update(alias.name.split(".")[0] for alias in node.names)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    imported.add(node.module.split(".")[0])
            self.assertFalse(imported & forbidden, (path.name, imported & forbidden))


class TestDocumentsAndSchema(unittest.TestCase):
    def test_audit_event_schema(self):
        schema_path = SKILL / "schemas" / "audit-event.v1.json"
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        self.assertEqual(schema["$schema"], "https://json-schema.org/draft/2020-12/schema")
        self.assertFalse(schema["additionalProperties"])
        self.assertEqual(
            set(schema["required"]),
            {"v", "source", "profile", "session", "call_id", "at", "server", "tool", "status"},
        )
        self.assertEqual(schema["properties"]["v"]["const"], 1)
        self.assertEqual(
            schema["properties"]["status"]["enum"], ["started", "ok", "error", "cancelled", "unknown"]
        )
        self.assertEqual(schema["properties"]["duration_ms"]["minimum"], 0)
        sample = event()
        self.assertTrue(set(sample).issubset(schema["properties"]))

    def test_audit_reference_covers_sources_privacy_and_personal_skill_flow(self):
        text = (SKILL / "references" / "audit.md").read_text(encoding="utf-8").lower()
        required = [
            "explicit folder",
            "separate consent",
            "30 days",
            "never reads chat transcripts",
            "network",
            "symlinks",
            "capped",
            "incomplete-source",
            "observed",
            "available-no-events",
            "access-unconfirmed",
            "unknown-name",
            "suffix",
            "exact name",
            "preview",
            "diff",
            "rollback",
            "consent",
            "three sessions",
            "two distinct days",
            "templates/personal-skill.md",
            "skills/<name>/skill.md",
        ]
        for phrase in required:
            self.assertIn(phrase, text, phrase)

    def test_personal_skill_template_has_required_sections(self):
        text = (SKILL / "templates" / "personal-skill.md").read_text(encoding="utf-8")
        for heading in (
            "## Activation",
            "## Inputs",
            "## Sources",
            "## Safeguards",
            "## Synthetic example",
            "## Checks",
            "## Final format",
        ):
            self.assertIn(heading, text)
        lower = text.lower()
        self.assertIn("preview and diff", lower)
        self.assertIn("explicit consent", lower)
        self.assertIn("rollback", lower)
        self.assertIn("never overwrite", lower)


if __name__ == "__main__":
    unittest.main()
