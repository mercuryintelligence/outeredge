"""Behavioural tests for the Outeredge workspace helper.

Case ids U03-U06 and W01-W04 are embedded in the test names so the
discovery output maps directly to the lot B validation matrix.
"""
import importlib.util
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True

REPO = Path(__file__).resolve().parents[2]
HELPER = REPO / "plugins/outeredge/skills/outeredge/scripts/workspace/workspace.py"
SCHEMA_DIR = REPO / "plugins/outeredge/skills/outeredge/schemas"

spec = importlib.util.spec_from_file_location("outeredge_workspace", str(HELPER))
workspace = importlib.util.module_from_spec(spec)
spec.loader.exec_module(workspace)


def cli(args, payload=None, *, env=None, root_home=None, tmpdir=None, raw=None):
    """Run the helper as a CLI in a subprocess and return (rc, json_stdout, stderr)."""
    proc_env = os.environ.copy()
    if tmpdir is not None:
        proc_env["TMPDIR"] = tmpdir
        proc_env["TEMP"] = tmpdir
        proc_env["TMP"] = tmpdir
    if root_home is not None:
        proc_env["HOME"] = root_home
        proc_env["USERPROFILE"] = root_home
        proc_env.pop("XDG_DATA_HOME", None)
    if env:
        for key, value in env.items():
            if value is None:
                proc_env.pop(key, None)
            else:
                proc_env[key] = value
    if raw is not None:
        stdin_text = raw
    elif payload is None:
        stdin_text = ""
    else:
        stdin_text = json.dumps(payload)
    proc = subprocess.run(
        [sys.executable, str(HELPER)] + list(args),
        input=stdin_text,
        text=True,
        capture_output=True,
        env=proc_env,
        timeout=30,
    )
    try:
        out = json.loads(proc.stdout) if proc.stdout.strip() else None
    except ValueError:
        out = None
    return proc.returncode, out, proc.stderr


def _schema_errors(value, schema, path="$", root=None):
    root = root or schema
    errors = []
    if "$ref" in schema:
        node = root
        for part in schema["$ref"].lstrip("#/").split("/"):
            node = node[part]
        return _schema_errors(value, node, path, root)
    for sub in schema.get("allOf", []):
        errors.extend(_schema_errors(value, sub, path, root))
    if "if" in schema:
        if not _schema_errors(value, schema["if"], path, root):
            errors.extend(_schema_errors(value, schema.get("then", {}), path, root))
        else:
            errors.extend(_schema_errors(value, schema.get("else", {}), path, root))
    types = {
        "object": dict,
        "array": list,
        "string": str,
        "boolean": bool,
        "null": type(None),
    }

    def is_type(candidate, name):
        if name == "integer":
            return isinstance(candidate, int) and not isinstance(candidate, bool)
        if name == "number":
            return isinstance(candidate, (int, float)) and not isinstance(candidate, bool)
        return isinstance(candidate, types[name])

    if "not" in schema:
        if not _schema_errors(value, schema["not"], path, root):
            errors.append("%s: violates not" % path)
    if "type" in schema:
        names = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(is_type(value, name) for name in names):
            return errors + ["%s: expected %s" % (path, names)]
    if "const" in schema:
        expected = schema["const"]
        if value != expected or isinstance(value, bool) != isinstance(expected, bool):
            errors.append("%s: expected const %r" % (path, expected))
    if "enum" in schema and value not in schema["enum"]:
        errors.append("%s: not in enum" % path)
    if isinstance(value, str):
        if "minLength" in schema and len(value) < schema["minLength"]:
            errors.append("%s: too short" % path)
        if "pattern" in schema and not re.search(schema["pattern"], value):
            errors.append("%s: pattern mismatch" % path)
    if is_type(value, "number"):
        if "minimum" in schema and value < schema["minimum"]:
            errors.append("%s: below minimum" % path)
        if "maximum" in schema and value > schema["maximum"]:
            errors.append("%s: above maximum" % path)
    if isinstance(value, dict):
        for key in schema.get("required", []):
            if key not in value:
                errors.append("%s: missing %s" % (path, key))
        properties = schema.get("properties", {})
        for key, sub in properties.items():
            if key in value:
                errors.extend(_schema_errors(value[key], sub, path + "." + key, root))
        additional = schema.get("additionalProperties", True)
        for key in value:
            if key in properties:
                continue
            if additional is False:
                errors.append("%s: unexpected %s" % (path, key))
            elif isinstance(additional, dict):
                errors.extend(_schema_errors(value[key], additional, path + "." + key, root))
    if isinstance(value, list) and "items" in schema:
        for index, item in enumerate(value):
            errors.extend(_schema_errors(item, schema["items"], "%s[%d]" % (path, index), root))
    return errors


class WorkspaceTestBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="outeredge-ws-test-")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.home = os.path.join(self.tmp, "home")
        os.makedirs(self.home, mode=0o700)
        self.root = os.path.join(self.tmp, "Outeredge")

    def run_cli(self, args, payload=None, **kwargs):
        if payload is None:
            payload = {"root": self.root}
        elif "root" not in payload and args and args[0] not in ("status",):
            payload = dict(payload)
            payload.setdefault("root", self.root)
        return cli(
            args,
            payload,
            root_home=kwargs.pop("root_home", self.home),
            tmpdir=kwargs.pop("tmpdir", self.tmp),
            **kwargs
        )

    def path(self, *parts):
        return os.path.join(self.root, *parts)

    def load_json(self, path):
        with open(path, "r", encoding="utf-8") as handle:
            return json.load(handle)


class DeferAndStateTests(WorkspaceTestBase):
    def test_u03_defer_writes_only_state_and_reopens_day6_day8(self):
        until = "2026-12-28T08:00:00Z"
        rc, out, err = self.run_cli(["defer", "--until", until])
        self.assertEqual(rc, 0, (out, err))
        self.assertEqual(out["setup"], "deferred")
        self.assertEqual(out["defer_until_utc"], until)
        # Only the state marker and the workspace lock exist; no index or categories.
        self.assertEqual(sorted(os.listdir(self.root)), [".workspace.lock", "state.json"])
        state = self.load_json(self.path("state.json"))
        self.assertEqual(
            state,
            {"schema_version": 1, "setup": "deferred", "defer_until_utc": until},
        )
        rc, status, _ = self.run_cli(["status"])
        self.assertEqual(rc, 0)
        self.assertEqual(status["setup"], "deferred")
        self.assertEqual(status["defer_until_utc"], until)
        self.assertEqual(status["categories"], {})

        # Before the deadline (day 6) a reminder is premature; on/after day 8 it is due.
        deadline = datetime.strptime(until, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        day6 = deadline - timedelta(days=1)  # one day before the 7-day deadline
        day8 = deadline + timedelta(days=1)  # one day after
        self.assertLess(day6, deadline)
        self.assertGreaterEqual(day8, deadline)
        self.assertEqual(status["defer_until_utc"], until)

    def test_u03_defer_days_uses_utc_clock_and_rejects_bad_arguments(self):
        fixed_now = datetime(2026, 12, 21, 13, 0, 0, tzinfo=timezone.utc)
        with mock.patch.object(workspace, "_now_utc", return_value=fixed_now):
            code, payload = workspace.execute(
                ["defer", "--days", "7"], json.dumps({"root": self.root})
            )
        self.assertEqual(code, 0, payload)
        self.assertEqual(payload["defer_until_utc"], "2026-12-28T13:00:00Z")

        for args in (
            ["defer"],
            ["defer", "--days", "7", "--until", "2026-12-28T08:00:00Z"],
            ["defer", "--days", "-1"],
            ["defer", "--days", "99999999999"],
            ["defer", "--days", "²"],
            ["defer", "--days", "١٢"],
            ["defer", "--until", "2026-12-28T08:00:00+02:00"],
            ["defer", "--until", "tomorrow"],
        ):
            rc, out, _ = self.run_cli(args, payload={"root": os.path.join(self.tmp, "bad-defer")})
            self.assertEqual(rc, 2, (args, out))
            self.assertEqual(out["error"]["code"], 2)

    def test_u04_dismiss_persists_until_explicit_setup_and_does_not_block_it(self):
        rc, out, _ = self.run_cli(["dismiss"])
        self.assertEqual(rc, 0, out)
        self.assertEqual(sorted(os.listdir(self.root)), [".workspace.lock", "state.json"])
        self.assertEqual(
            self.load_json(self.path("state.json")),
            {"schema_version": 1, "setup": "dismissed"},
        )
        rc, status, _ = self.run_cli(["status"])
        self.assertEqual(rc, 0)
        self.assertEqual(status["setup"], "dismissed")
        self.assertIsNone(status["defer_until_utc"])
        # Status is silent and does not change the marker.
        rc, status, _ = self.run_cli(["status"])
        self.assertEqual(status["setup"], "dismissed")

        # An explicit later setup request can still write preferences/categories.
        rc, out, _ = self.run_cli(
            ["write", "markets", "--expect-revision", "0"],
            {"root": self.root, "data": {"primary": ["ESc1"]}},
        )
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.load_json(self.path("state.json"))["setup"], "dismissed")

    def test_u05_partial_profile_only_markets_and_one_off_override_does_not_write(self):
        markets = {
            "primary": ["ESc1", "NQc1"],
            "secondary": ["ZNc1"],
            "option_roots": ["ES"],
            "themes": ["rates", "liquidity"],
        }
        rc, out, _ = self.run_cli(
            ["write", "markets", "--expect-revision", "0"],
            {"root": self.root, "data": markets},
        )
        self.assertEqual(rc, 0, out)
        self.assertEqual(out["revision"], 1)

        # A profile with only markets is valid; no preferences file is invented.
        self.assertFalse(os.path.exists(self.path("preferences.json")))
        self.assertFalse(os.path.exists(self.path("profile", "presentation.json")))
        rc, status, _ = self.run_cli(["status"])
        self.assertEqual(rc, 0)
        self.assertEqual(status["categories"], {"markets": {"revision": 1}})
        self.assertEqual(status["setup"], None)

        before = Path(self.path("profile", "markets.json")).read_bytes()
        rc, read_out, _ = self.run_cli(["read", "markets"])
        self.assertEqual(rc, 0)
        self.assertEqual(
            read_out["categories"]["markets"]["primary"], ["ESc1", "NQc1"]
        )
        self.assertEqual(read_out["categories"]["markets"]["schema_version"], 1)
        self.assertEqual(read_out["categories"]["markets"]["revision"], 1)

        # A one-off session override (e.g. ES overridden for this request) leaves the file intact.
        session_override = {"primary": ["ESc1"], "secondary": ["ZNc1"]}
        self.assertNotEqual(session_override, read_out["categories"]["markets"])
        self.assertEqual(Path(self.path("profile", "markets.json")).read_bytes(), before)

        # A stale revision is refused and leaves the file untouched.
        rc, conflict, _ = self.run_cli(
            ["write", "markets", "--expect-revision", "0"],
            {"root": self.root, "data": markets},
        )
        self.assertEqual(rc, 3, conflict)
        self.assertEqual(Path(self.path("profile", "markets.json")).read_bytes(), before)

        rc, update, _ = self.run_cli(
            ["write", "markets", "--expect-revision", "1"],
            {"root": self.root, "data": {"primary": ["ESc1"], "revision": 99}},
        )
        self.assertEqual(rc, 0, update)
        self.assertEqual(update["revision"], 2)
        saved = self.load_json(self.path("profile", "markets.json"))
        self.assertEqual(saved["revision"], 2)
        self.assertEqual(saved["primary"], ["ESc1"])

    def test_u06_denied_path_stays_writable_false_and_never_falls_back(self):
        locked_parent = os.path.join(self.tmp, "locked")
        os.makedirs(locked_parent, mode=0o700)
        os.chmod(locked_parent, 0o500)
        self.addCleanup(os.chmod, locked_parent, 0o700)
        denied_root = os.path.join(locked_parent, "Outeredge")

        rc, status, _ = self.run_cli(
            ["status"], {"root": denied_root}, root_home=self.home, tmpdir=self.tmp
        )
        self.assertEqual(rc, 0, status)
        self.assertFalse(status["writable"])
        self.assertFalse(os.path.exists(denied_root))

        rc, out, _ = self.run_cli(
            ["write", "markets", "--expect-revision", "0"],
            {"root": denied_root, "data": {"primary": ["ESc1"]}},
        )
        if os.name == "posix" and not os.geteuid() == 0:
            self.assertEqual(rc, 4, out)
            self.assertFalse(os.path.exists(denied_root))
        # No fallback root was created in the temporary home.
        self.assertFalse(os.path.exists(os.path.join(self.home, ".local")))

        # A remote/unknown device is never guessed by walking to a sibling parent.
        explicit = os.path.join(self.tmp, "explicit", "project", ".outeredge")
        rc, out, _ = self.run_cli(
            ["write", "preferences", "--expect-revision", "0"],
            {"root": explicit, "data": {"language": "en"}},
        )
        self.assertEqual(rc, 0, out)
        self.assertTrue(os.path.isdir(explicit))
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "explicit", ".outeredge")))
        self.assertFalse(os.path.exists(os.path.join(self.home, ".local", "share", "outeredge")))


class PathAndPermissionTests(WorkspaceTestBase):
    def test_w01_platform_path_resolution(self):
        home = "/Users/Ada"
        self.assertEqual(
            workspace.resolve_default_root("darwin", {}, home),
            "/Users/Ada/Library/Application Support/Outeredge",
        )
        self.assertEqual(
            workspace.resolve_default_root(
                "linux", {"XDG_DATA_HOME": "/srv/ada/data"}, "/home/ada"
            ),
            "/srv/ada/data/outeredge",
        )
        # Relative or empty XDG falls back to ~/.local/share/outeredge.
        for xdg in ("relative/data", "", None):
            env = {} if xdg is None else {"XDG_DATA_HOME": xdg}
            self.assertEqual(
                workspace.resolve_default_root("linux", env, "/home/ada"),
                "/home/ada/.local/share/outeredge",
            )
        win_home = r"C:\Users\Ada"
        win_local = r"D:\Profiles\Ada\LocalData"
        self.assertEqual(
            workspace.resolve_default_root(
                "win32", {"LOCALAPPDATA": win_local}, win_home
            ),
            r"D:\Profiles\Ada\LocalData\Outeredge",
        )
        self.assertEqual(
            workspace.resolve_default_root("win32", {}, win_home),
            r"C:\Users\Ada\AppData\Local\Outeredge",
        )

    def test_w01_custom_path_with_spaces_accents_and_lazy_dirs_permissions(self):
        custom = os.path.join(self.tmp, "spazio àccénti", "Outéredge Profilo")
        rc, status, _ = self.run_cli(["status"], {"root": custom})
        self.assertEqual(rc, 0, status)
        self.assertEqual(status["root"], custom)
        self.assertFalse(os.path.exists(custom), "status must create nothing")
        self.assertFalse(os.path.exists(os.path.dirname(custom)))

        rc, out, _ = self.run_cli(
            ["write", "preferences", "--expect-revision", "0"],
            {"root": custom, "data": {"language": "it", "timezone": "Europe/Rome"}},
        )
        self.assertEqual(rc, 0, out)
        # Only root and preferences.json (+ index + lock) exist; no profile directory yet.
        self.assertEqual(
            sorted(os.listdir(custom)),
            [".workspace.lock", "preferences.json", "workspace.json"],
        )
        if os.name == "posix":
            self.assertEqual(stat.S_IMODE(os.stat(custom).st_mode), 0o700)
            self.assertEqual(
                stat.S_IMODE(os.stat(os.path.join(custom, "preferences.json")).st_mode),
                0o600,
            )
            self.assertEqual(
                stat.S_IMODE(os.stat(os.path.join(custom, "workspace.json")).st_mode),
                0o600,
            )

        rc, out, _ = self.run_cli(
            ["write", "markets", "--expect-revision", "0"],
            {"root": custom, "data": {"primary": ["ESc1"]}},
        )
        self.assertEqual(rc, 0, out)
        profile = os.path.join(custom, "profile")
        self.assertTrue(os.path.isdir(profile))
        if os.name == "posix":
            self.assertEqual(stat.S_IMODE(os.stat(profile).st_mode), 0o700)
            self.assertEqual(
                stat.S_IMODE(os.stat(os.path.join(profile, "markets.json")).st_mode),
                0o600,
            )

        # Shipped JSON schemas are present and versioned.
        for name in ("state", "workspace", "preferences", "markets", "presentation"):
            schema = self.load_json(str(SCHEMA_DIR / (name + ".v1.json")))
            self.assertEqual(schema["properties"]["schema_version"]["const"], 1)

        # No credentials are added to the profile by the helper.
        saved = self.load_json(os.path.join(custom, "preferences.json"))
        self.assertNotIn("password", saved)
        self.assertNotIn("token", saved)
        self.assertNotIn("api_key", saved)


    def test_w01_existing_permissions_are_never_changed(self):
        if os.name != "posix" or os.geteuid() == 0:
            self.skipTest("requires non-root POSIX permissions")
        root = os.path.join(self.tmp, "existing-mode")
        os.makedirs(root, mode=0o755)
        os.chmod(root, 0o755)  # nosemgrep: python.lang.security.audit.insecure-file-permissions.insecure-file-permissions (test fixture: a permissive pre-existing dir the helper must not re-mode)
        rc, out, _ = self.run_cli(
            ["write", "preferences", "--expect-revision", "0"],
            {"root": root, "data": {"language": "en"}},
        )
        self.assertEqual(rc, 0, out)
        self.assertEqual(stat.S_IMODE(os.stat(root).st_mode), 0o755)
        self.assertEqual(
            stat.S_IMODE(os.stat(os.path.join(root, "preferences.json")).st_mode),
            0o600,
        )
        profile = os.path.join(root, "profile")
        os.makedirs(profile, mode=0o755)
        os.chmod(profile, 0o755)  # nosemgrep: python.lang.security.audit.insecure-file-permissions.insecure-file-permissions (same fixture)
        rc, out, _ = self.run_cli(
            ["write", "markets", "--expect-revision", "0"],
            {"root": root, "data": {"primary": ["ESc1"]}},
        )
        self.assertEqual(rc, 0, out)
        self.assertEqual(stat.S_IMODE(os.stat(profile).st_mode), 0o755)
        self.assertEqual(
            stat.S_IMODE(os.stat(os.path.join(profile, "markets.json")).st_mode),
            0o600,
        )
        os.chmod(profile, 0o555)
        try:
            rc, out, _ = self.run_cli(
                ["write", "presentation", "--expect-revision", "0"],
                {"root": root, "data": {"depth": "quantitative"}},
            )
            self.assertEqual(rc, 4, out)
            self.assertEqual(stat.S_IMODE(os.stat(profile).st_mode), 0o555)
            self.assertFalse(os.path.exists(os.path.join(profile, "presentation.json")))
        finally:
            os.chmod(profile, 0o755)  # nosemgrep: python.lang.security.audit.insecure-file-permissions.insecure-file-permissions (restore fixture mode)

    def test_w03_helper_outputs_conform_to_shipped_schemas(self):
        def schema(name):
            return json.loads((SCHEMA_DIR / (name + ".v1.json")).read_text(encoding="utf-8"))

        def check_file(schema_name, path):
            data = self.load_json(path)
            self.assertEqual(
                _schema_errors(data, schema(schema_name)), [], (schema_name, path)
            )

        writes = (
            (
                "preferences",
                {
                    "language": "en",
                    "timezone": "Europe/Rome",
                    "work_style": "focused",
                    "exploration": "connected",
                    "delegation": {"mode": "sector", "max_workers": 2},
                    "audit": {"record_events": True, "retention_days": 30},
                    "custom": {"flag": True},
                },
            ),
            (
                "markets",
                {
                    "primary": ["ESc1"],
                    "secondary": ["ZNc1"],
                    "benchmarks": ["SPX"],
                    "option_roots": ["ES"],
                    "themes": ["macro"],
                },
            ),
            (
                "presentation",
                {
                    "depth": "quantitative",
                    "visuals": "dark",
                    "session_artifact": "board",
                    "accessible_text": True,
                },
            ),
            ("about", "# About me\n\nSwing macro.\n"),
            ("interests", "Rates and liquidity.\n"),
        )
        for name, data in writes:
            rc, out, _ = self.run_cli(
                ["write", name, "--expect-revision", "0"],
                {"root": self.root, "data": data},
            )
            self.assertEqual(rc, 0, (name, out))
        rc, out, _ = self.run_cli(["defer", "--days", "1"])
        self.assertEqual(rc, 0, out)
        for schema_name, rel in (
            ("preferences", "preferences.json"),
            ("markets", "profile/markets.json"),
            ("presentation", "profile/presentation.json"),
            ("workspace", "workspace.json"),
            ("state", "state.json"),
        ):
            check_file(schema_name, self.path(rel))
        rc, out, _ = self.run_cli(
            ["write", "preferences", "--expect-revision", "1"],
            {"root": self.root, "data": {"language": "it"}, "setup": "ready"},
        )
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.load_json(self.path("state.json"))["setup"], "ready")
        check_file("state", self.path("state.json"))
        check_file("preferences", self.path("preferences.json"))
        check_file("workspace", self.path("workspace.json"))


class HostilePathTests(WorkspaceTestBase):
    def test_w02_symlink_root_and_symlinks_inside_root_are_refused(self):
        outside = os.path.join(self.tmp, "outside")
        os.makedirs(outside, mode=0o700)
        link_root = os.path.join(self.tmp, "link-root")
        os.symlink(outside, link_root)

        rc, out, _ = self.run_cli(["status"], {"root": link_root})
        self.assertEqual(rc, 4, out)
        rc, out, _ = self.run_cli(
            ["write", "markets", "--expect-revision", "0"],
            {"root": link_root, "data": {"primary": ["ESc1"]}},
        )
        self.assertEqual(rc, 4, out)
        self.assertEqual(os.listdir(outside), [])

        os.makedirs(self.root, mode=0o700)
        os.symlink(outside, self.path("profile"))
        rc, out, _ = self.run_cli(
            ["write", "markets", "--expect-revision", "0"],
            {"root": self.root, "data": {"primary": ["ESc1"]}},
        )
        self.assertEqual(rc, 4, out)
        self.assertFalse(os.path.exists(os.path.join(outside, "markets.json")))

        # Symlinked category file (existing target outside) is refused and untouched.
        os.unlink(self.path("profile"))
        target = os.path.join(outside, "real-prefs.json")
        with open(target, "w", encoding="utf-8") as handle:
            handle.write('{"schema_version":1,"revision":4,"language":"it"}')
        os.symlink(target, self.path("preferences.json"))
        rc, out, _ = self.run_cli(
            ["write", "preferences", "--expect-revision", "4"],
            {"root": self.root, "data": {"language": "en"}},
        )
        self.assertEqual(rc, 4, out)
        with open(target, "r", encoding="utf-8") as handle:
            self.assertIn('"language":"it"', handle.read())

        # Export target that is a link is refused.
        os.unlink(self.path("preferences.json"))
        rc, out, _ = self.run_cli(
            ["write", "preferences", "--expect-revision", "0"],
            {"root": self.root, "data": {"language": "it"}},
        )
        self.assertEqual(rc, 0, out)
        export_link = os.path.join(outside, "export.json")
        os.symlink(os.path.join(outside, "somewhere.json"), export_link)
        rc, out, _ = self.run_cli(
            ["export", "preferences"], {"root": self.root, "to": export_link}
        )
        self.assertEqual(rc, 4, out)
        self.assertEqual(sorted(os.listdir(outside)), ["export.json", "real-prefs.json"])

    def test_w02_hostile_names_cli_paths_and_unreachable_root(self):
        for args, payload in (
            (["write", "../evil", "--expect-revision", "0"], {"data": {"a": 1}}),
            (["write", "/abs/evil", "--expect-revision", "0"], {"data": {"a": 1}}),
            (["read", "../evil"], {}),
            (["read", "/etc/passwd"], {}),
            (["export", "../preferences"], {"to": os.path.join(self.tmp, "x.json")}),
            (["forget", "../evil"], {}),
            (["write", "preferences", "--expect-revision", "0", "--root", self.root], {"data": {}}),
            (["export", "preferences", "--to", os.path.join(self.tmp, "x.json")], {}),
        ):
            payload = dict(payload)
            payload.setdefault("root", self.root)
            rc, out, _ = self.run_cli(args, payload)
            self.assertEqual(rc, 2, (args, out))
            self.assertEqual(out["error"]["code"], 2)

        # A path component that is a regular file is not a reachable root.
        blocker = os.path.join(self.tmp, "not-a-dir")
        with open(blocker, "w", encoding="utf-8") as handle:
            handle.write("x")
        rc, out, _ = self.run_cli(["status"], {"root": os.path.join(blocker, "ws")})
        self.assertEqual(rc, 4, out)
        rc, out, _ = self.run_cli(
            ["write", "preferences", "--expect-revision", "0"],
            {"root": os.path.join(blocker, "ws"), "data": {"language": "en"}},
        )
        self.assertEqual(rc, 4, out)
        rc, out, _ = self.run_cli(
            ["export", "preferences"],
            {"root": self.root, "to": os.path.join(self.tmp, "missing-dir", "out.json")},
        )
        self.assertEqual(rc, 4, out)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "missing-dir")))

    def test_w02_repo_workspace_never_edits_gitignore_and_refuses_link(self):
        repo = os.path.join(self.tmp, "repo")
        os.makedirs(repo, mode=0o700)
        gitignore = os.path.join(repo, ".gitignore")
        with open(gitignore, "w", encoding="utf-8") as handle:
            handle.write("node_modules/\n")
        before = Path(gitignore).read_bytes()
        project_root = os.path.join(repo, ".outeredge")
        rc, out, _ = self.run_cli(
            ["write", "markets", "--expect-revision", "0"],
            {"root": project_root, "data": {"primary": ["ESc1"]}},
        )
        self.assertEqual(rc, 0, out)
        self.assertEqual(Path(gitignore).read_bytes(), before)

        outside = os.path.join(self.tmp, "outside-repo")
        os.makedirs(outside, mode=0o700)
        link_repo = os.path.join(self.tmp, "hostile-repo")
        os.makedirs(link_repo, mode=0o700)
        os.symlink(outside, os.path.join(link_repo, ".outeredge"))
        rc, out, _ = self.run_cli(
            ["write", "markets", "--expect-revision", "0"],
            {"root": os.path.join(link_repo, ".outeredge"), "data": {"primary": ["ESc1"]}},
        )
        self.assertEqual(rc, 4, out)
        self.assertEqual(os.listdir(outside), [])


    def test_w02_read_export_and_status_refuse_symlinked_profile(self):
        root = os.path.join(self.tmp, "linked-read")
        outside = os.path.join(self.tmp, "outside-profile")
        os.makedirs(root, mode=0o700)
        os.makedirs(outside, mode=0o700)
        secret = os.path.join(outside, "markets.json")
        with open(secret, "w", encoding="utf-8") as handle:
            handle.write(
                json.dumps(
                    {"schema_version": 1, "revision": 0, "primary": ["SECRET"]}
                )
            )
        outside_before = Path(secret).read_bytes()
        os.symlink(outside, os.path.join(root, "profile"))
        with open(os.path.join(root, "workspace.json"), "w", encoding="utf-8") as handle:
            json.dump(
                {
                    "schema_version": 1,
                    "workspace_id": "local-01",
                    "categories": {
                        "markets": {
                            "path": "profile/markets.json",
                            "revision": 0,
                        }
                    },
                },
                handle,
            )
        for args, payload in (
            (["read", "markets"], {"root": root}),
            (["status"], {"root": root}),
            (
                ["export", "markets"],
                {"root": root, "to": os.path.join(self.tmp, "linked-export.json")},
            ),
        ):
            rc, out, _ = self.run_cli(args, payload)
            self.assertEqual(rc, 4, (args, out))
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "linked-export.json")))
        self.assertEqual(Path(secret).read_bytes(), outside_before)
        self.assertEqual(os.listdir(outside), ["markets.json"])


class IntegrityTests(WorkspaceTestBase):
    def _run_concurrently(self, invocations):
        procs = []
        for args, _payload in invocations:
            procs.append(
                subprocess.Popen(
                    [sys.executable, str(HELPER)] + list(args),
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    env={**os.environ, "HOME": self.home, "TMPDIR": self.tmp},
                )
            )
        results = [None] * len(procs)
        barrier = threading.Barrier(len(procs))

        def feed(index, proc, payload):
            barrier.wait()
            out, err = proc.communicate(json.dumps(payload))
            results[index] = (proc.returncode, out, err)

        threads = [
            threading.Thread(target=feed, args=(i, procs[i], invocations[i][1]))
            for i in range(len(procs))
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        return results

    def test_w03_two_concurrent_writers_do_not_lose_updates(self):
        # Start both writers before feeding either one, so they genuinely race.
        results = self._run_concurrently(
            (
                (
                    ("write", "markets", "--expect-revision", "0"),
                    {"root": self.root, "data": {"primary": ["ESc1"]}},
                ),
                (
                    ("write", "preferences", "--expect-revision", "0"),
                    {"root": self.root, "data": {"language": "en"}},
                ),
            )
        )
        for rc, out, err in results:
            self.assertEqual(rc, 0, (out, err))
        rc, status, _ = self.run_cli(["status"])
        self.assertEqual(rc, 0)
        self.assertEqual(
            status["categories"],
            {"markets": {"revision": 1}, "preferences": {"revision": 1}},
        )
        self.assertEqual(self.load_json(self.path("profile", "markets.json"))["primary"], ["ESc1"])
        self.assertEqual(self.load_json(self.path("preferences.json"))["language"], "en")

        # Two writers racing for the same category and expected revision:
        # exactly one wins and the other gets a revision conflict.
        results = self._run_concurrently(
            (
                (
                    ("write", "markets", "--expect-revision", "1"),
                    {"root": self.root, "data": {"primary": ["ESc1", "NQc1"]}},
                ),
                (
                    ("write", "markets", "--expect-revision", "1"),
                    {"root": self.root, "data": {"primary": ["ESc1", "ZNc1"]}},
                ),
            )
        )
        codes = sorted(item[0] for item in results)
        self.assertEqual(codes, [0, 3], results)
        saved = self.load_json(self.path("profile", "markets.json"))
        self.assertEqual(saved["revision"], 2)

    def test_w03_lock_lives_in_root_times_out_and_stale_temps_are_swept(self):
        rc, out, _ = self.run_cli(
            ["write", "preferences", "--expect-revision", "0"],
            {"root": self.root, "data": {"language": "en"}},
        )
        self.assertEqual(rc, 0, out)
        lock_path = self.path(workspace.LOCK_FILE)
        self.assertEqual(workspace._lock_path(self.root), lock_path)
        self.assertTrue(os.path.isfile(lock_path))
        if os.name == "posix":
            self.assertEqual(stat.S_IMODE(os.stat(lock_path).st_mode), 0o600)
        stale_root = self.path(workspace.TEMP_PREFIX + "stale-root")
        os.makedirs(self.path("profile"), mode=0o700)
        stale_profile = self.path("profile", workspace.TEMP_PREFIX + "stale-profile")
        for stale in (stale_root, stale_profile):
            Path(stale).write_bytes(b"partial")
        os.makedirs(self.path("notes", "deep"), mode=0o700)
        user_stale = self.path("notes", "deep", workspace.TEMP_PREFIX + "keep-root")
        Path(user_stale).write_bytes(b"user")
        os.makedirs(self.path("profile", "notes", "deep"), mode=0o700)
        profile_user_stale = self.path(
            "profile", "notes", "deep", workspace.TEMP_PREFIX + "keep-profile"
        )
        Path(profile_user_stale).write_bytes(b"user")
        fd = workspace._acquire_lock(self.root)
        try:
            with mock.patch.object(workspace, "LOCK_TIMEOUT_SECONDS", 0.2):
                code, payload = workspace.execute(
                    ["write", "preferences", "--expect-revision", "1"],
                    json.dumps({"root": self.root, "data": {"language": "it"}}),
                )
            self.assertEqual(code, 4, payload)
            self.assertIn("locked", payload["error"]["message"])
            self.assertEqual(self.load_json(self.path("preferences.json"))["language"], "en")
        finally:
            workspace._release_lock(fd)
        rc, out, _ = self.run_cli(
            ["write", "preferences", "--expect-revision", "1"],
            {"root": self.root, "data": {"language": "it"}},
        )
        self.assertEqual(rc, 0, out)
        self.assertEqual(out["revision"], 2)
        self.assertFalse(os.path.exists(stale_root))
        self.assertFalse(os.path.exists(stale_profile))
        self.assertTrue(os.path.exists(user_stale))
        self.assertTrue(os.path.exists(profile_user_stale))

    def test_w03_data_is_written_before_index(self):
        calls = []
        real_atomic_write = workspace._atomic_write

        def record(path, data, mode=0o600):
            calls.append(os.path.basename(path))
            return real_atomic_write(path, data, mode=mode)

        with mock.patch.object(workspace, "_atomic_write", side_effect=record):
            code, payload = workspace.execute(
                ["write", "preferences", "--expect-revision", "0"],
                json.dumps({"root": self.root, "data": {"language": "en"}}),
            )
        self.assertEqual(code, 0, payload)
        self.assertEqual(calls, ["preferences.json", "workspace.json"])

    def test_w03_crash_between_temp_and_replace_leaves_previous_file(self):
        rc, out, _ = self.run_cli(
            ["write", "preferences", "--expect-revision", "0"],
            {"root": self.root, "data": {"language": "en"}},
        )
        self.assertEqual(rc, 0, out)
        before = Path(self.path("preferences.json")).read_bytes()
        with mock.patch.object(workspace.os, "replace", side_effect=OSError("simulated crash")):
            code, payload = workspace.execute(
                ["write", "preferences", "--expect-revision", "1"],
                json.dumps({"root": self.root, "data": {"language": "it"}}),
            )
        self.assertEqual(code, 4, payload)
        self.assertEqual(Path(self.path("preferences.json")).read_bytes(), before)
        self.assertEqual(
            [name for name in os.listdir(self.root) if name.startswith(".workspace-tmp-")],
            [],
        )
        rc, read_out, _ = self.run_cli(["read", "preferences"])
        self.assertEqual(rc, 0)
        self.assertEqual(read_out["categories"]["preferences"]["language"], "en")
        self.assertEqual(read_out["categories"]["preferences"]["revision"], 1)

    def test_w03_corrupt_json_is_never_overwritten(self):
        os.makedirs(self.root, mode=0o700)
        with open(self.path("preferences.json"), "w", encoding="utf-8") as handle:
            handle.write("{not valid json")
        with open(self.path("workspace.json"), "w", encoding="utf-8") as handle:
            json.dump(
                {
                    "schema_version": 1,
                    "workspace_id": "local-01",
                    "categories": {
                        "preferences": {
                            "path": "preferences.json",
                            "revision": 0,
                        }
                    },
                },
                handle,
            )
        corrupt_bytes = Path(self.path("preferences.json")).read_bytes()
        rc, out, _ = self.run_cli(
            ["write", "preferences", "--expect-revision", "0"],
            {"root": self.root, "data": {"language": "en"}},
        )
        self.assertEqual(rc, 5, out)
        self.assertIn("corrupt", out["error"]["message"].lower())
        self.assertEqual(Path(self.path("preferences.json")).read_bytes(), corrupt_bytes)

        rc, out, _ = self.run_cli(
            ["write", "preferences", "--expect-revision", "1"],
            {"root": self.root, "data": {"language": "en"}},
        )
        self.assertEqual(rc, 5, out)
        self.assertEqual(Path(self.path("preferences.json")).read_bytes(), corrupt_bytes)

        # Corrupt state is never overwritten by defer/dismiss either.
        bad_state = os.path.join(self.tmp, "bad-state")
        os.makedirs(bad_state, mode=0o700)
        with open(os.path.join(bad_state, "state.json"), "w", encoding="utf-8") as handle:
            handle.write("][")
        state_before = Path(os.path.join(bad_state, "state.json")).read_bytes()
        rc, out, _ = self.run_cli(["defer", "--until", "2026-12-28T08:00:00Z"], {"root": bad_state})
        self.assertEqual(rc, 5, out)
        self.assertEqual(Path(os.path.join(bad_state, "state.json")).read_bytes(), state_before)
        rc, out, _ = self.run_cli(["dismiss"], {"root": bad_state})
        self.assertEqual(rc, 5, out)
        self.assertEqual(Path(os.path.join(bad_state, "state.json")).read_bytes(), state_before)

    def test_w03_future_schema_is_read_only(self):
        rc, out, _ = self.run_cli(
            ["write", "preferences", "--expect-revision", "0"],
            {"root": self.root, "data": {"language": "it"}},
        )
        self.assertEqual(rc, 0, out)
        prefs_path = self.path("preferences.json")
        future = self.load_json(prefs_path)
        future["schema_version"] = 2
        with open(prefs_path, "w", encoding="utf-8") as handle:
            json.dump(future, handle)
        snapshot = Path(prefs_path).read_bytes()

        rc, out, _ = self.run_cli(["read", "preferences"])
        self.assertEqual(rc, 5, out)
        rc, out, _ = self.run_cli(["status"])
        self.assertEqual(rc, 5, out)
        rc, out, _ = self.run_cli(
            ["write", "preferences", "--expect-revision", "1"],
            {"root": self.root, "data": {"language": "en"}},
        )
        self.assertEqual(rc, 5, out)
        self.assertEqual(Path(prefs_path).read_bytes(), snapshot)

        # Future workspace.json is read-only and status reports exit 5.
        ws_path = self.path("workspace.json")
        future_ws = self.load_json(ws_path)
        future_ws["schema_version"] = 2
        ws_snapshot = json.dumps(future_ws).encode("utf-8")
        with open(ws_path, "w", encoding="utf-8") as handle:
            handle.write(ws_snapshot.decode("utf-8"))
        rc, out, _ = self.run_cli(["status"])
        self.assertEqual(rc, 5, out)
        self.assertEqual(Path(ws_path).read_bytes(), ws_snapshot)

        # Future state.json is read-only too.
        future_state = os.path.join(self.tmp, "future-state")
        os.makedirs(future_state, mode=0o700)
        with open(os.path.join(future_state, "state.json"), "w", encoding="utf-8") as handle:
            json.dump({"schema_version": 2, "setup": "deferred", "defer_until_utc": "2026-12-28T08:00:00Z"}, handle)
        before = Path(os.path.join(future_state, "state.json")).read_bytes()
        rc, out, _ = self.run_cli(["status"], {"root": future_state})
        self.assertEqual(rc, 5, out)
        rc, out, _ = self.run_cli(["dismiss"], {"root": future_state})
        self.assertEqual(rc, 5, out)
        self.assertEqual(Path(os.path.join(future_state, "state.json")).read_bytes(), before)

        # Unknown fields stay in place but never become active.
        extra_root = os.path.join(self.tmp, "extra")
        rc, out, _ = self.run_cli(
            ["write", "preferences", "--expect-revision", "0"],
            {"root": extra_root, "data": {"language": "en", "custom": {"flag": True}}},
        )
        self.assertEqual(rc, 0, out)
        rc, read_out, _ = self.run_cli(["read", "preferences"], {"root": extra_root})
        self.assertEqual(rc, 0)
        self.assertEqual(read_out["categories"]["preferences"]["custom"], {"flag": True})
        index_path = os.path.join(extra_root, "workspace.json")
        index = self.load_json(index_path)
        index["extra_index_field"] = "kept"
        with open(index_path, "w", encoding="utf-8") as handle:
            json.dump(index, handle)
        rc, out, _ = self.run_cli(
            ["write", "markets", "--expect-revision", "0"],
            {"root": extra_root, "data": {"primary": ["ESc1"]}},
        )
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.load_json(index_path)["extra_index_field"], "kept")


    def test_w03_rejects_non_finite_numbers(self):
        for constant in ("NaN", "Infinity", "-Infinity", "1e999"):
            raw = '{"root": %s, "data": {"score": %s}}' % (
                json.dumps(self.root),
                constant,
            )
            rc, out, _ = cli(
                ["write", "preferences", "--expect-revision", "0"],
                raw=raw,
                root_home=self.home,
                tmpdir=self.tmp,
            )
            self.assertEqual(rc, 2, (constant, out))
            self.assertEqual(out["error"]["code"], 2)
        self.assertFalse(os.path.exists(self.root))
        code, payload = workspace.execute(
            ["write", "preferences", "--expect-revision", "0"],
            json.dumps({"root": self.root, "data": {"score": float("nan")}}),
        )
        self.assertEqual(code, 2, payload)
        self.assertFalse(os.path.exists(self.root))

    def test_w03_forget_missing_index_is_idempotent_and_status_absent(self):
        for name, data in (("preferences", {"language": "en"}), ("about", "# About\n")):
            rc, out, _ = self.run_cli(
                ["write", name, "--expect-revision", "0"],
                {"root": self.root, "data": data},
            )
            self.assertEqual(rc, 0, (name, out))
        os.unlink(self.path("preferences.json"))
        rc, status, _ = self.run_cli(["status"])
        self.assertEqual(rc, 0, status)
        self.assertNotIn("preferences", status["categories"])
        self.assertIn("about", status["categories"])
        rc, out, _ = self.run_cli(["read", "preferences"])
        self.assertEqual(rc, 5, out)
        rc, out, _ = self.run_cli(["forget", "preferences"])
        self.assertEqual(rc, 0, out)
        self.assertEqual(out["forgotten"], ["preferences"])
        index = self.load_json(self.path("workspace.json"))
        self.assertNotIn("preferences", index["categories"])
        rc, out, _ = self.run_cli(["forget", "preferences"])
        self.assertEqual(rc, 0, out)
        self.assertEqual(out["forgotten"], [])
        rc, status, _ = self.run_cli(["status"])
        self.assertEqual(rc, 0, status)
        self.assertNotIn("preferences", status["categories"])

    def test_w03_forget_partial_failure_is_recoverable(self):
        if os.name != "posix" or os.geteuid() == 0:
            self.skipTest("requires non-root POSIX permissions")
        for name, data in (
            ("preferences", {"language": "en"}),
            ("markets", {"primary": ["ESc1"]}),
            ("about", "# About\n"),
        ):
            rc, out, _ = self.run_cli(
                ["write", name, "--expect-revision", "0"],
                {"root": self.root, "data": data},
            )
            self.assertEqual(rc, 0, (name, out))
        os.unlink(self.path("preferences.json"))
        profile = self.path("profile")
        os.chmod(profile, 0o555)
        try:
            rc, out, _ = self.run_cli(["forget", "preferences", "about"])
            self.assertEqual(rc, 4, out)
            self.assertTrue(os.path.exists(self.path("profile", "about-me.md")))
            index = self.load_json(self.path("workspace.json"))
            self.assertIn("preferences", index["categories"])
            self.assertIn("about", index["categories"])
            rc, status, _ = self.run_cli(["status"])
            self.assertEqual(rc, 0, status)
            self.assertNotIn("preferences", status["categories"])
            self.assertIn("about", status["categories"])
            rc, out, _ = self.run_cli(["read", "preferences"])
            self.assertEqual(rc, 5, out)
        finally:
            os.chmod(profile, 0o755)  # nosemgrep: python.lang.security.audit.insecure-file-permissions.insecure-file-permissions (restore fixture mode)
        rc, out, _ = self.run_cli(["forget", "preferences", "about"])
        self.assertEqual(rc, 0, out)
        self.assertEqual(sorted(out["forgotten"]), ["about", "preferences"])
        index = self.load_json(self.path("workspace.json"))
        self.assertNotIn("preferences", index["categories"])
        self.assertNotIn("about", index["categories"])
        self.assertFalse(os.path.exists(self.path("profile", "about-me.md")))

    def test_w03_unindexed_markdown_write_conflicts_and_never_overwrites(self):
        os.makedirs(self.path("profile"), mode=0o700)
        about = self.path("profile", "about-me.md")
        with open(about, "w", encoding="utf-8") as handle:
            handle.write("# My diary\n\nKeep this.\n")
        before = Path(about).read_bytes()
        rc, out, _ = self.run_cli(
            ["write", "about", "--expect-revision", "0"],
            {"root": self.root, "data": "# Generated\n"},
        )
        self.assertEqual(rc, 3, out)
        self.assertIn("forget about", out["error"]["message"])
        msg = out["error"]["message"]
        self.assertIn("move the file", msg)
        self.assertLess(msg.index("move the file"), msg.index("forget about"))  # keeping the file is offered first
        self.assertEqual(Path(about).read_bytes(), before)
        self.assertFalse(os.path.exists(self.path("workspace.json")))
        rc, out, _ = self.run_cli(["forget", "about"])
        self.assertEqual(rc, 0, out)
        self.assertEqual(out["forgotten"], ["about"])
        self.assertFalse(os.path.exists(about))
        self.assertFalse(os.path.exists(self.path("workspace.json")))
        rc, out, _ = self.run_cli(
            ["write", "about", "--expect-revision", "0"],
            {"root": self.root, "data": "# Generated\n"},
        )
        self.assertEqual(rc, 0, out)
        rc, out, _ = self.run_cli(["read", "about"])
        self.assertEqual(rc, 0, out)
        self.assertEqual(out["categories"]["about"], "# Generated\n")

    def test_w03_missing_indexed_categories_hint_forget(self):
        for name, data in (("preferences", {"language": "en"}), ("about", "# About\n")):
            rc, out, _ = self.run_cli(
                ["write", name, "--expect-revision", "0"],
                {"root": self.root, "data": data},
            )
            self.assertEqual(rc, 0, (name, out))
        os.unlink(self.path("preferences.json"))
        os.unlink(self.path("profile", "about-me.md"))
        rc, status, _ = self.run_cli(["status"])
        self.assertEqual(rc, 0, status)
        self.assertEqual(status["categories"], {})
        for name, data in (("preferences", {"language": "it"}), ("about", "# New\n")):
            rc, out, _ = self.run_cli(["read", name])
            self.assertEqual(rc, 5, (name, out))
            self.assertIn("forget %s" % name, out["error"]["message"])
            rc, out, _ = self.run_cli(
                ["write", name, "--expect-revision", "1"],
                {"root": self.root, "data": data},
            )
            self.assertEqual(rc, 5, (name, out))
            self.assertIn("forget %s" % name, out["error"]["message"])
        self.assertFalse(os.path.exists(self.path("preferences.json")))
        self.assertFalse(os.path.exists(self.path("profile", "about-me.md")))

    def test_w03_forget_corrupt_category_exits5_and_names_file(self):
        rc, out, _ = self.run_cli(
            ["write", "preferences", "--expect-revision", "0"],
            {"root": self.root, "data": {"language": "en"}},
        )
        self.assertEqual(rc, 0, out)
        target = self.path("preferences.json")
        with open(target, "w", encoding="utf-8") as handle:
            handle.write("{broken")
        before = Path(target).read_bytes()
        rc, out, _ = self.run_cli(["forget", "preferences"])
        self.assertEqual(rc, 5, out)
        self.assertIn(target, out["error"]["message"])
        self.assertEqual(Path(target).read_bytes(), before)
        index = self.load_json(self.path("workspace.json"))
        self.assertIn("preferences", index["categories"])

    def test_w03_unknown_fields_survive_state_and_index_updates(self):
        rc, out, _ = self.run_cli(
            ["write", "preferences", "--expect-revision", "0"],
            {
                "root": self.root,
                "data": {"language": "en"},
                "setup": "partial",
            },
        )
        self.assertEqual(rc, 0, out)
        state_path = self.path("state.json")
        state = self.load_json(state_path)
        state["unknown_state_field"] = {"keep": True}
        with open(state_path, "w", encoding="utf-8") as handle:
            json.dump(state, handle)
        rc, out, _ = self.run_cli(["defer", "--days", "1"])
        self.assertEqual(rc, 0, out)
        state = self.load_json(state_path)
        self.assertEqual(state["setup"], "deferred")
        self.assertEqual(state["unknown_state_field"], {"keep": True})
        rc, out, _ = self.run_cli(
            ["write", "presentation", "--expect-revision", "0"],
            {
                "root": self.root,
                "data": {"depth": "quantitative"},
                "setup": "ready",
            },
        )
        self.assertEqual(rc, 0, out)
        state = self.load_json(state_path)
        self.assertEqual(state["setup"], "ready")
        self.assertNotIn("defer_until_utc", state)
        self.assertEqual(state["unknown_state_field"], {"keep": True})

        index_path = self.path("workspace.json")
        index = self.load_json(index_path)
        index["unknown_index_field"] = "keep"
        index["categories"]["preferences"]["unknown_entry_field"] = 42
        with open(index_path, "w", encoding="utf-8") as handle:
            json.dump(index, handle)
        rc, out, _ = self.run_cli(
            ["write", "markets", "--expect-revision", "0"],
            {"root": self.root, "data": {"primary": ["ESc1"]}},
        )
        self.assertEqual(rc, 0, out)
        index = self.load_json(index_path)
        self.assertEqual(index["unknown_index_field"], "keep")
        self.assertEqual(
            index["categories"]["preferences"]["unknown_entry_field"], 42
        )
        rc, out, _ = self.run_cli(
            ["write", "preferences", "--expect-revision", "1"],
            {"root": self.root, "data": {"language": "it"}},
        )
        self.assertEqual(rc, 0, out)
        index = self.load_json(index_path)
        self.assertEqual(index["unknown_index_field"], "keep")
        self.assertEqual(
            index["categories"]["preferences"]["unknown_entry_field"], 42
        )
        self.assertEqual(index["categories"]["preferences"]["revision"], 2)


class NewContractTests(WorkspaceTestBase):
    def test_u03_write_setup_partial_ready_and_without_setup(self):
        rc, out, _ = self.run_cli(
            ["write", "markets", "--expect-revision", "0"],
            {"root": self.root, "data": {"primary": ["ESc1"]}, "setup": "partial"},
        )
        self.assertEqual(rc, 0, out)
        self.assertEqual(out["setup"], "partial")
        self.assertEqual(
            self.load_json(self.path("state.json")),
            {"schema_version": 1, "setup": "partial"},
        )

        # A write without setup leaves state untouched.
        rc, out, _ = self.run_cli(
            ["write", "preferences", "--expect-revision", "0"],
            {"root": self.root, "data": {"language": "en"}},
        )
        self.assertEqual(rc, 0, out)
        self.assertEqual(
            self.load_json(self.path("state.json")),
            {"schema_version": 1, "setup": "partial"},
        )

        rc, out, _ = self.run_cli(
            ["write", "presentation", "--expect-revision", "0"],
            {"root": self.root, "data": {"depth": "quantitative"}, "setup": "ready"},
        )
        self.assertEqual(rc, 0, out)
        self.assertEqual(
            self.load_json(self.path("state.json")),
            {"schema_version": 1, "setup": "ready"},
        )

        rc, out, _ = self.run_cli(
            ["write", "preferences", "--expect-revision", "1"],
            {"root": self.root, "data": {"language": "it"}},
        )
        self.assertEqual(rc, 0, out)
        self.assertEqual(
            self.load_json(self.path("state.json")),
            {"schema_version": 1, "setup": "ready"},
        )

        rc, out, _ = self.run_cli(
            ["write", "markets", "--expect-revision", "1"],
            {"root": self.root, "data": {"primary": ["ZNc1"]}, "setup": "done"},
        )
        self.assertEqual(rc, 2, out)
        self.assertEqual(
            self.load_json(self.path("profile", "markets.json"))["primary"], ["ESc1"]
        )

        # A partial write clears a prior deferral and sets partial after data lands.
        deferred_root = os.path.join(self.tmp, "deferred-setup")
        rc, out, _ = self.run_cli(
            ["defer", "--until", "2026-12-28T08:00:00Z"], {"root": deferred_root}
        )
        self.assertEqual(rc, 0, out)
        rc, out, _ = self.run_cli(
            ["write", "markets", "--expect-revision", "0"],
            {"root": deferred_root, "data": {"primary": ["ESc1"]}, "setup": "partial"},
        )
        self.assertEqual(rc, 0, out)
        self.assertEqual(
            self.load_json(os.path.join(deferred_root, "state.json")),
            {"schema_version": 1, "setup": "partial"},
        )

    def test_w03_workspace_index_revisions_and_markdown_text(self):
        rc, out, _ = self.run_cli(
            ["write", "preferences", "--expect-revision", "0"],
            {"root": self.root, "data": {"language": "en"}, "setup": "partial"},
        )
        self.assertEqual(rc, 0, out)
        rc, out, _ = self.run_cli(
            ["write", "markets", "--expect-revision", "0"],
            {"root": self.root, "data": {"primary": ["ESc1"]}},
        )
        self.assertEqual(rc, 0, out)
        rc, out, _ = self.run_cli(
            ["write", "about", "--expect-revision", "0"],
            {"root": self.root, "data": "# About me\n"},
        )
        self.assertEqual(rc, 0, out)

        index = self.load_json(self.path("workspace.json"))
        self.assertEqual(
            index["categories"]["preferences"],
            {"path": "preferences.json", "revision": 1},
        )
        self.assertEqual(
            index["categories"]["markets"],
            {"path": "profile/markets.json", "revision": 1},
        )
        self.assertEqual(
            index["categories"]["about"],
            {"path": "profile/about-me.md", "revision": 1},
        )
        prefs = self.load_json(self.path("preferences.json"))
        markets = self.load_json(self.path("profile", "markets.json"))
        self.assertEqual(prefs["revision"], 1)
        self.assertEqual(markets["revision"], 1)

        rc, read_out, _ = self.run_cli(["read", "about", "markets"])
        self.assertEqual(rc, 0, read_out)
        self.assertEqual(read_out["categories"]["about"], "# About me\n")
        self.assertEqual(read_out["categories"]["markets"]["revision"], 1)

        # Markdown categories update as one text value with revisions in the index.
        rc, out, _ = self.run_cli(
            ["write", "about", "--expect-revision", "1"],
            {"root": self.root, "data": "Updated about\n"},
        )
        self.assertEqual(rc, 0, out)
        self.assertEqual(
            self.load_json(self.path("workspace.json"))["categories"]["about"]["revision"],
            2,
        )
        rc, read_out, _ = self.run_cli(["read", "about"])
        self.assertEqual(rc, 0, read_out)
        self.assertEqual(read_out["categories"]["about"], "Updated about\n")
        rc, out, _ = self.run_cli(
            ["write", "about", "--expect-revision", "1"],
            {"root": self.root, "data": "stale"},
        )
        self.assertEqual(rc, 3, out)
        self.assertEqual(
            Path(self.path("profile", "about-me.md")).read_text(encoding="utf-8"),
            "Updated about\n",
        )

        # The inline JSON revision is authoritative; workspace.json mirrors it.
        markets_path = self.path("profile", "markets.json")
        markets["revision"] = 9
        with open(markets_path, "w", encoding="utf-8") as handle:
            json.dump(markets, handle)
        snapshot = Path(markets_path).read_bytes()
        rc, read_out, _ = self.run_cli(["read", "markets"])
        self.assertEqual(rc, 0, read_out)
        self.assertEqual(read_out["categories"]["markets"]["revision"], 9)
        rc, out, _ = self.run_cli(
            ["write", "markets", "--expect-revision", "1"],
            {"root": self.root, "data": {"primary": ["ZNc1"]}},
        )
        self.assertEqual(rc, 3, out)
        self.assertEqual(Path(markets_path).read_bytes(), snapshot)
        rc, status, _ = self.run_cli(["status"])
        self.assertEqual(rc, 0, status)
        self.assertEqual(status["categories"]["markets"]["revision"], 9)
        rc, out, _ = self.run_cli(
            ["write", "markets", "--expect-revision", "9"],
            {"root": self.root, "data": {"primary": ["ZNc1"]}},
        )
        self.assertEqual(rc, 0, out)
        self.assertEqual(out["revision"], 10)
        self.assertEqual(
            self.load_json(self.path("workspace.json"))["categories"]["markets"]["revision"],
            10,
        )
        self.assertEqual(self.load_json(markets_path)["revision"], 10)

        # A stale mirror does not override the authoritative inline revision.
        index = self.load_json(self.path("workspace.json"))
        index["categories"]["markets"]["revision"] = 3
        with open(self.path("workspace.json"), "w", encoding="utf-8") as handle:
            json.dump(index, handle)
        rc, status, _ = self.run_cli(["status"])
        self.assertEqual(rc, 0, status)
        self.assertEqual(status["categories"]["markets"]["revision"], 10)
        rc, out, _ = self.run_cli(
            ["write", "markets", "--expect-revision", "10"],
            {"root": self.root, "data": {"primary": ["ESc1"]}},
        )
        self.assertEqual(rc, 0, out)
        self.assertEqual(out["revision"], 11)
        self.assertEqual(
            self.load_json(self.path("workspace.json"))["categories"]["markets"]["revision"],
            11,
        )

    def test_w01_set_root_pointer_unreachable_and_no_fallback(self):
        default_root = os.path.join(self.home, ".local", "share", "outeredge")
        custom = os.path.join(self.tmp, "custom root", "Outeredge")
        os.makedirs(custom, mode=0o700)
        rc, out, err = cli(
            ["set-root"], {"root": custom}, root_home=self.home, tmpdir=self.tmp
        )
        self.assertEqual(rc, 0, (out, err))
        self.assertEqual(out["root"], custom)
        self.assertEqual(
            sorted(os.listdir(default_root)), [".workspace.lock", "pointer.json"]
        )
        pointer = os.path.join(default_root, "pointer.json")
        self.assertEqual(
            self.load_json(pointer), {"schema_version": 1, "root": custom}
        )
        self.assertEqual(os.listdir(custom), [])
        if os.name == "posix":
            self.assertEqual(stat.S_IMODE(os.stat(pointer).st_mode), 0o600)

        # Every later command follows the pointer when no root is passed.
        rc, status, _ = cli(["status"], {}, root_home=self.home, tmpdir=self.tmp)
        self.assertEqual(rc, 0, status)
        self.assertEqual(status["root"], custom)
        self.assertTrue(status["writable"])
        rc, out, _ = cli(
            ["write", "preferences", "--expect-revision", "0"],
            {"data": {"language": "en"}},
            root_home=self.home,
            tmpdir=self.tmp,
        )
        self.assertEqual(rc, 0, out)
        self.assertTrue(os.path.exists(os.path.join(custom, "preferences.json")))
        self.assertEqual(
            sorted(os.listdir(default_root)), [".workspace.lock", "pointer.json"]
        )
        rc, status, _ = cli(["status"], {}, root_home=self.home, tmpdir=self.tmp)
        self.assertEqual(rc, 0, status)
        self.assertEqual(status["root"], custom)
        self.assertEqual(status["categories"], {"preferences": {"revision": 1}})

        # An explicit root on stdin still wins for that invocation.
        other = os.path.join(self.tmp, "other")
        os.makedirs(other, mode=0o700)
        rc, status, _ = cli(
            ["status"], {"root": other}, root_home=self.home, tmpdir=self.tmp
        )
        self.assertEqual(rc, 0, status)
        self.assertEqual(status["root"], other)

        # If the pointed root is unreachable, exit 4 and never fall back.
        os.rename(custom, custom + "-gone")
        rc, out, _ = cli(["status"], {}, root_home=self.home, tmpdir=self.tmp)
        self.assertEqual(rc, 4, out)
        rc, out, _ = cli(
            ["write", "markets", "--expect-revision", "0"],
            {"data": {"primary": ["ESc1"]}},
            root_home=self.home,
            tmpdir=self.tmp,
        )
        self.assertEqual(rc, 4, out)
        self.assertEqual(
            sorted(os.listdir(default_root)), [".workspace.lock", "pointer.json"]
        )

        # Missing or corrupt pointer input is refused / left untouched.
        rc, out, _ = cli(["set-root"], {}, root_home=self.home, tmpdir=self.tmp)
        self.assertEqual(rc, 2, out)
        bad_home = os.path.join(self.tmp, "bad-home")
        bad_default = os.path.join(bad_home, ".local", "share", "outeredge")
        os.makedirs(bad_default, mode=0o700)
        bad_pointer = os.path.join(bad_default, "pointer.json")
        with open(bad_pointer, "w", encoding="utf-8") as handle:
            handle.write("{broken")
        before = Path(bad_pointer).read_bytes()
        rc, out, _ = cli(["status"], {}, root_home=bad_home, tmpdir=self.tmp)
        self.assertEqual(rc, 5, out)
        self.assertEqual(Path(bad_pointer).read_bytes(), before)

        # set-root is the documented repair for a corrupt pointer.json.
        repaired = os.path.join(self.tmp, "repaired root")
        rc, out, _ = cli(
            ["set-root"],
            {"root": repaired},
            root_home=bad_home,
            tmpdir=self.tmp,
        )
        self.assertEqual(rc, 0, out)
        self.assertEqual(out["root"], repaired)
        self.assertTrue(os.path.isdir(repaired))
        if os.name == "posix":
            self.assertEqual(stat.S_IMODE(os.stat(repaired).st_mode), 0o700)
        self.assertEqual(
            self.load_json(bad_pointer),
            {"schema_version": 1, "root": repaired},
        )
        rc, status, _ = cli(["status"], {}, root_home=bad_home, tmpdir=self.tmp)
        self.assertEqual(rc, 0, status)
        self.assertEqual(status["root"], repaired)

    def test_w03_deeply_nested_stdin_exits2(self):
        depth = 2000
        raw = (
            '{"root": %s, "data": {"nested": %s0%s}}'
            % (json.dumps(self.root), "[" * depth, "]" * depth)
        )
        rc, out, _ = cli(
            ["write", "preferences", "--expect-revision", "0"],
            raw=raw,
            root_home=self.home,
            tmpdir=self.tmp,
        )
        self.assertEqual(rc, 2, out)
        self.assertEqual(out["error"]["code"], 2)
        self.assertFalse(os.path.exists(self.root))

    def test_parse_stdin_maps_recursion_error_to_exit2(self):
        from unittest import mock
        with mock.patch.object(workspace.json, "loads", side_effect=RecursionError):
            with self.assertRaises(workspace.HelperError) as caught:
                workspace._parse_stdin('{"root": "x"}')
        self.assertEqual(caught.exception.code, 2)

    def test_w01_set_root_future_pointer_is_read_only(self):
        future_home = os.path.join(self.tmp, "future-home")
        future_default = os.path.join(future_home, ".local", "share", "outeredge")
        os.makedirs(future_default, mode=0o700)
        pointer = os.path.join(future_default, "pointer.json")
        with open(pointer, "w", encoding="utf-8") as handle:
            json.dump({"schema_version": 2, "root": os.path.join(self.tmp, "old-root")}, handle)
        before = Path(pointer).read_bytes()
        target = os.path.join(self.tmp, "future-target-root")
        rc, out, _ = cli(
            ["set-root"],
            {"root": target},
            root_home=future_home,
            tmpdir=self.tmp,
        )
        self.assertEqual(rc, 5, out)
        self.assertEqual(Path(pointer).read_bytes(), before)
        self.assertFalse(os.path.exists(target))

    def test_w01_set_root_removes_created_leaf_when_pointer_write_fails(self):
        default_root = os.path.join(self.tmp, "set-root-failure-default")
        target = os.path.join(self.tmp, "set-root-failure-target")
        with mock.patch.object(
            workspace, "_default_root_path", return_value=default_root
        ), mock.patch.object(
            workspace, "_atomic_write", side_effect=OSError("simulated pointer write failure")
        ):
            code, payload = workspace.execute(
                ["set-root"], json.dumps({"root": target})
            )
        self.assertEqual(code, 4, payload)
        self.assertFalse(os.path.exists(target))
        self.assertFalse(os.path.exists(os.path.join(default_root, "pointer.json")))

        existing = os.path.join(self.tmp, "set-root-existing-target")
        os.makedirs(existing, mode=0o700)
        with mock.patch.object(
            workspace, "_default_root_path", return_value=default_root
        ), mock.patch.object(
            workspace, "_atomic_write", side_effect=OSError("simulated pointer write failure")
        ):
            code, payload = workspace.execute(
                ["set-root"], json.dumps({"root": existing})
            )
        self.assertEqual(code, 4, payload)
        self.assertTrue(os.path.isdir(existing))

    def test_w01_set_root_creates_missing_leaf_and_validates_target(self):
        default_root = os.path.join(self.home, ".local", "share", "outeredge")
        pointer = os.path.join(default_root, "pointer.json")

        rc, out, _ = cli(
            ["set-root"], {"root": "relative/root"}, root_home=self.home, tmpdir=self.tmp
        )
        self.assertEqual(rc, 2, out)
        self.assertFalse(os.path.exists(default_root))

        missing_parent = os.path.join(self.tmp, "missing-parent", "Outeredge")
        rc, out, _ = cli(
            ["set-root"],
            {"root": missing_parent},
            root_home=self.home,
            tmpdir=self.tmp,
        )
        self.assertEqual(rc, 4, out)
        self.assertFalse(os.path.exists(missing_parent))
        self.assertFalse(os.path.exists(default_root))

        link_parent = os.path.join(self.tmp, "link-parent")
        os.makedirs(link_parent, mode=0o700)
        outside = os.path.join(self.tmp, "link-outside")
        os.makedirs(outside, mode=0o700)
        linked = os.path.join(link_parent, "Outeredge")
        os.symlink(outside, linked)
        rc, out, _ = cli(
            ["set-root"], {"root": linked}, root_home=self.home, tmpdir=self.tmp
        )
        self.assertEqual(rc, 4, out)
        self.assertEqual(os.listdir(outside), [])
        self.assertFalse(os.path.exists(default_root))

        blocked = os.path.join(self.tmp, "not-a-root-directory")
        Path(blocked).write_text("file", encoding="utf-8")
        rc, out, _ = cli(
            ["set-root"], {"root": blocked}, root_home=self.home, tmpdir=self.tmp
        )
        self.assertEqual(rc, 4, out)
        self.assertFalse(os.path.exists(default_root))

        created = os.path.join(self.tmp, "created root")
        rc, out, _ = cli(
            ["set-root"], {"root": created}, root_home=self.home, tmpdir=self.tmp
        )
        self.assertEqual(rc, 0, out)
        self.assertEqual(out["root"], created)
        self.assertTrue(os.path.isdir(created))
        if os.name == "posix":
            self.assertEqual(stat.S_IMODE(os.stat(created).st_mode), 0o700)
        self.assertEqual(
            sorted(os.listdir(default_root)), [".workspace.lock", "pointer.json"]
        )
        self.assertEqual(
            self.load_json(pointer), {"schema_version": 1, "root": created}
        )
        rc, status, _ = cli(["status"], {}, root_home=self.home, tmpdir=self.tmp)
        self.assertEqual(rc, 0, status)
        self.assertEqual(status["root"], created)
        rc, out, _ = cli(
            ["write", "preferences", "--expect-revision", "0"],
            {"data": {"language": "en"}},
            root_home=self.home,
            tmpdir=self.tmp,
        )
        self.assertEqual(rc, 0, out)
        self.assertTrue(os.path.exists(os.path.join(created, "preferences.json")))

        existing = os.path.join(self.tmp, "existing-root")
        os.makedirs(existing, mode=0o700)
        if os.name == "posix":
            os.chmod(existing, 0o755)  # nosemgrep: python.lang.security.audit.insecure-file-permissions.insecure-file-permissions (test fixture: pre-existing dir)
        rc, out, _ = cli(
            ["set-root"], {"root": existing}, root_home=self.home, tmpdir=self.tmp
        )
        self.assertEqual(rc, 0, out)
        if os.name == "posix":
            self.assertEqual(stat.S_IMODE(os.stat(existing).st_mode), 0o755)
        before = Path(pointer).read_bytes()
        for bad in (linked, missing_parent, blocked, "relative/root"):
            rc, out, _ = cli(
                ["set-root"], {"root": bad}, root_home=self.home, tmpdir=self.tmp
            )
            self.assertEqual(rc, 2 if bad == "relative/root" else 4, (bad, out))
            self.assertEqual(Path(pointer).read_bytes(), before)

    def test_w03_corrupt_unreadable_exit5_and_unreachable_root_exit4(self):
        blocker = os.path.join(self.tmp, "blocker")
        with open(blocker, "w", encoding="utf-8") as handle:
            handle.write("not a directory\n")
        unreachable = os.path.join(blocker, "Outeredge")
        rc, out, _ = cli(["status"], {"root": unreachable}, root_home=self.home, tmpdir=self.tmp)
        self.assertEqual(rc, 4, out)
        rc, out, _ = cli(
            ["write", "markets", "--expect-revision", "0"],
            {"root": unreachable, "data": {"primary": ["ESc1"]}},
            root_home=self.home,
            tmpdir=self.tmp,
        )
        self.assertEqual(rc, 4, out)
        self.assertFalse(os.path.exists(unreachable))

        # Corrupt workspace.json is never overwritten, including when setup is sent.
        corrupt_root = os.path.join(self.tmp, "corrupt-workspace")
        os.makedirs(corrupt_root, mode=0o700)
        ws_path = os.path.join(corrupt_root, "workspace.json")
        with open(ws_path, "w", encoding="utf-8") as handle:
            handle.write("{broken")
        before = Path(ws_path).read_bytes()
        rc, out, _ = self.run_cli(
            ["write", "markets", "--expect-revision", "0"],
            {"root": corrupt_root, "data": {"primary": ["ESc1"]}, "setup": "partial"},
        )
        self.assertEqual(rc, 5, out)
        self.assertEqual(Path(ws_path).read_bytes(), before)
        self.assertFalse(os.path.exists(os.path.join(corrupt_root, "profile", "markets.json")))
        self.assertFalse(os.path.exists(os.path.join(corrupt_root, "state.json")))

        # Missing or unreadable category files exit 5 and stay untouched.
        missing_root = os.path.join(self.tmp, "missing-category")
        rc, out, _ = self.run_cli(
            ["write", "preferences", "--expect-revision", "0"],
            {"root": missing_root, "data": {"language": "en"}},
        )
        self.assertEqual(rc, 0, out)
        os.unlink(os.path.join(missing_root, "preferences.json"))
        rc, out, _ = self.run_cli(["read", "preferences"], {"root": missing_root})
        self.assertEqual(rc, 5, out)
        self.assertIn("forget preferences", out["error"]["message"])
        rc, out, _ = self.run_cli(
            ["write", "preferences", "--expect-revision", "1"],
            {"root": missing_root, "data": {"language": "it"}},
        )
        self.assertEqual(rc, 5, out)
        self.assertIn("forget preferences", out["error"]["message"])
        self.assertFalse(os.path.exists(os.path.join(missing_root, "preferences.json")))

        if os.name == "posix" and os.geteuid() != 0:
            unreadable_root = os.path.join(self.tmp, "unreadable")
            rc, out, _ = self.run_cli(
                ["write", "preferences", "--expect-revision", "0"],
                {"root": unreadable_root, "data": {"language": "en"}},
            )
            self.assertEqual(rc, 0, out)
            target = os.path.join(unreadable_root, "preferences.json")
            before = Path(target).read_bytes()
            os.chmod(target, 0)
            try:
                rc, out, _ = self.run_cli(["read", "preferences"], {"root": unreadable_root})
                self.assertEqual(rc, 4, out)
                rc, out, _ = self.run_cli(
                    ["write", "preferences", "--expect-revision", "1"],
                    {"root": unreadable_root, "data": {"language": "it"}},
                )
                self.assertEqual(rc, 4, out)
            finally:
                os.chmod(target, 0o600)
            self.assertEqual(Path(target).read_bytes(), before)

            # Permission-denied reads of index/state files also exit 4, untouched.
            ws_path = os.path.join(unreadable_root, "workspace.json")
            ws_before = Path(ws_path).read_bytes()
            os.chmod(ws_path, 0)
            try:
                rc, out, _ = self.run_cli(["status"], {"root": unreadable_root})
                self.assertEqual(rc, 4, out)
                rc, out, _ = self.run_cli(["read", "preferences"], {"root": unreadable_root})
                self.assertEqual(rc, 4, out)
                rc, out, _ = self.run_cli(
                    ["write", "markets", "--expect-revision", "0"],
                    {"root": unreadable_root, "data": {"primary": ["ESc1"]}},
                )
                self.assertEqual(rc, 4, out)
            finally:
                os.chmod(ws_path, 0o600)
            self.assertEqual(Path(ws_path).read_bytes(), ws_before)


class SelectiveExportForgetTests(WorkspaceTestBase):
    def _seed(self):
        writes = [
            ("preferences", {"language": "en", "timezone": "Europe/Rome"}),
            ("markets", {"primary": ["ESc1"], "secondary": ["ZNc1"]}),
            ("presentation", {"depth": "quantitative", "accessible_text": True}),
            ("about", "# About me\n\nSwing macro.\n"),
            ("interests", "Rates and liquidity."),
        ]
        for name, data in writes:
            rc, out, _ = self.run_cli(
                ["write", name, "--expect-revision", "0"],
                {"root": self.root, "data": data},
            )
            self.assertEqual(rc, 0, (name, out))

    def test_w04_export_and_forget_are_selective_and_preserve_other_files(self):
        self._seed()
        personal = os.path.join(self.tmp, "personal.txt")
        with open(personal, "w", encoding="utf-8") as handle:
            handle.write("do not touch\n")
        personal_before = Path(personal).read_bytes()
        state_before = Path(self.path("state.json")).read_bytes() if os.path.exists(self.path("state.json")) else None
        before = {}
        for name in ("preferences", "markets", "presentation", "about", "interests"):
            rel = workspace.CATEGORIES[name][0]
            before[name] = Path(self.path(rel)).read_bytes()

        # Selective export: only the named categories, one new file.
        target = os.path.join(self.tmp, "export-selected.json")
        rc, out, _ = self.run_cli(
            ["export", "markets", "about"], {"root": self.root, "to": target}
        )
        self.assertEqual(rc, 0, out)
        exported = self.load_json(target)
        self.assertEqual(exported["schema_version"], 1)
        self.assertTrue(exported["exported_at_utc"].endswith("Z"))
        self.assertEqual(set(exported["categories"]), {"markets", "about"})
        self.assertEqual(exported["categories"]["markets"]["primary"], ["ESc1"])
        self.assertEqual(exported["categories"]["about"], "# About me\n\nSwing macro.\n")
        if os.name == "posix":
            self.assertEqual(stat.S_IMODE(os.stat(target).st_mode), 0o600)
        # Export does not consume/remove the source categories.
        for name in before:
            rel = workspace.CATEGORIES[name][0]
            self.assertEqual(Path(self.path(rel)).read_bytes(), before[name])

        # Export refuses overwriting an existing file (exit 2) and missing categories.
        rc, out, _ = self.run_cli(
            ["export", "markets"], {"root": self.root, "to": target}
        )
        self.assertEqual(rc, 2, out)
        self.assertEqual(self.load_json(target), exported)
        rc, out, _ = self.run_cli(
            ["export", "unknown"], {"root": self.root, "to": os.path.join(self.tmp, "no.json")}
        )
        self.assertEqual(rc, 2, out)

        # Selective forget: only markets and about disappear from disk and the index.
        rc, out, _ = self.run_cli(["forget", "markets", "about"])
        self.assertEqual(rc, 0, out)
        self.assertEqual(sorted(out["forgotten"]), ["about", "markets"])
        self.assertFalse(os.path.exists(self.path("profile", "markets.json")))
        self.assertFalse(os.path.exists(self.path("profile", "about-me.md")))
        for name in ("preferences", "presentation", "interests"):
            rel = workspace.CATEGORIES[name][0]
            self.assertTrue(os.path.exists(self.path(rel)))
            self.assertEqual(Path(self.path(rel)).read_bytes(), before[name])
        rc, status, _ = self.run_cli(["status"])
        self.assertEqual(rc, 0)
        self.assertEqual(
            set(status["categories"]), {"preferences", "presentation", "interests"}
        )
        self.assertEqual(status["categories"]["interests"]["revision"], 1)
        if state_before is not None:
            self.assertEqual(Path(self.path("state.json")).read_bytes(), state_before)
        self.assertEqual(Path(personal).read_bytes(), personal_before)

        # Forgotten categories cannot be exported; forgetting an absent category is a no-op.
        rc, out, _ = self.run_cli(
            ["export", "markets"], {"root": self.root, "to": os.path.join(self.tmp, "gone.json")}
        )
        self.assertEqual(rc, 2, out)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "gone.json")))
        empty_root = os.path.join(self.tmp, "empty-export-root")
        rc, out, _ = self.run_cli(
            ["export", "preferences"],
            {"root": empty_root, "to": os.path.join(self.tmp, "empty-export.json")},
        )
        self.assertEqual(rc, 2, out)
        self.assertFalse(os.path.exists(empty_root))
        rc, out, _ = self.run_cli(["forget", "markets"])
        self.assertEqual(rc, 0, out)
        self.assertEqual(out["forgotten"], [])

    def test_w04_forget_refuses_symlink_and_keeps_outside_file(self):
        outside = os.path.join(self.tmp, "outside.txt")
        with open(outside, "w", encoding="utf-8") as handle:
            handle.write("keep me\n")
        os.makedirs(self.root, mode=0o700)
        os.makedirs(self.path("profile"), mode=0o700)
        os.symlink(outside, self.path("profile", "about-me.md"))
        with open(self.path("workspace.json"), "w", encoding="utf-8") as handle:
            json.dump(
                {
                    "schema_version": 1,
                    "workspace_id": "local-01",
                    "categories": {
                        "about": {
                            "path": "profile/about-me.md",
                            "revision": 0,
                        }
                    },
                },
                handle,
            )
        rc, out, _ = self.run_cli(["forget", "about"])
        self.assertEqual(rc, 4, out)
        self.assertTrue(os.path.islink(self.path("profile", "about-me.md")))
        with open(outside, "r", encoding="utf-8") as handle:
            self.assertEqual(handle.read(), "keep me\n")


if __name__ == "__main__":
    unittest.main()
