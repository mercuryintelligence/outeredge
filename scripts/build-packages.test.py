#!/usr/bin/env python3
"""Regression tests for scripts/build-packages.py: every gate must fail on bad input and pass on good input.

Each test copies the working tree into a temporary git repository, commits it as the base,
changes something, and runs the real script there.
"""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN_JSON = "plugins/outeredge/plugin.json"
HARNESSES = "docs/harnesses.json"


def git(repo, *args):
    return subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True).stdout


class BuildPackagesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        files = git(ROOT, "ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0")
        for name in filter(None, files):
            source = ROOT / name
            if source.is_file():
                target = self.repo / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
        git(self.repo, "init", "-q")
        git(self.repo, "-c", "user.name=t", "-c", "user.email=t@t", "add", "-A")
        git(self.repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "base")
        self.base = git(self.repo, "rev-parse", "HEAD").strip()

    def tearDown(self):
        self.tmp.cleanup()

    def run_script(self, *args):
        return subprocess.run([sys.executable, "scripts/build-packages.py", *args], cwd=self.repo, capture_output=True, text=True)

    def commit(self):
        git(self.repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qam", "change")

    def edit(self, path, old, new):
        target = self.repo / path
        text = target.read_text(encoding="utf-8")
        self.assertIn(old, text)
        target.write_text(text.replace(old, new, 1), encoding="utf-8")

    def set_version(self, version):
        data = json.loads((self.repo / PLUGIN_JSON).read_text())
        data["version"] = version
        (self.repo / PLUGIN_JSON).write_text(json.dumps(data, indent=2) + "\n")

    def edit_harnesses(self, change):
        path = self.repo / HARNESSES
        data = json.loads(path.read_text())
        change(data["harnesses"])
        path.write_text(json.dumps(data, indent=2) + "\n")

    def first_verified(self, rows):
        return next(row for row in rows if row["oauth"] == "verified")

    def assertFails(self, result, message):
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn(message, result.stderr)

    def assertPasses(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_clean_tree_passes(self):
        self.assertPasses(self.run_script("--check"))
        self.assertPasses(self.run_script("--bump-base", self.base))

    def test_plugin_change_without_bump_fails(self):
        self.edit("plugins/outeredge/skills/outeredge/SKILL.md", "\n", "\n\n")
        self.commit()
        self.assertFails(self.run_script("--bump-base", self.base), "not higher than")

    def test_downgrade_fails(self):
        self.set_version("0.0.1")
        self.commit()
        self.assertFails(self.run_script("--bump-base", self.base), "not higher than")

    def rebase_at(self, version):
        self.set_version(version)
        self.assertPasses(self.run_script())
        self.commit()
        return git(self.repo, "rev-parse", "HEAD").strip()

    def test_listed_reset_passes(self):
        base = self.rebase_at("3.0.1")
        self.set_version("1.0.0")
        self.assertPasses(self.run_script())
        self.commit()
        result = self.run_script("--bump-base", base)
        self.assertPasses(result)
        self.assertIn("version reset 3.0.1 -> 1.0.0", result.stdout)

    def test_unlisted_reset_fails(self):
        base = self.rebase_at("3.0.1")
        self.set_version("0.9.0")
        self.assertPasses(self.run_script())
        self.commit()
        self.assertFails(self.run_script("--bump-base", base), "not higher than")

    def test_change_after_reset_needs_bump(self):
        self.rebase_at("3.0.1")
        base = self.rebase_at("1.0.0")
        self.edit("plugins/outeredge/skills/outeredge/SKILL.md", "\n", "\n\n")
        self.commit()
        self.assertFails(self.run_script("--bump-base", base), "not higher than")

    def test_bump_without_regenerate_is_stale(self):
        self.set_version("99.0.0")
        self.assertFails(self.run_script("--check"), "Stale generated files")

    def test_bump_and_regenerate_passes(self):
        self.edit("plugins/outeredge/skills/outeredge/SKILL.md", "\n", "\n\n")
        self.set_version("99.0.0")
        self.assertPasses(self.run_script())
        self.commit()
        self.assertPasses(self.run_script("--check"))
        self.assertPasses(self.run_script("--bump-base", self.base))
        market = json.loads((self.repo / ".claude-plugin/marketplace.json").read_text())
        claude = json.loads((self.repo / "plugins/outeredge/.claude-plugin/plugin.json").read_text())
        self.assertEqual((market["plugins"][0]["version"], claude["version"]), ("99.0.0", "99.0.0"))

    def test_stripped_internal_flag_fails(self):
        self.edit(".claude/skills/gitnexus/gitnexus-cli/SKILL.md", "metadata:\n  internal: true\n", "")
        self.assertFails(self.run_script("--check"), "internal: true")

    def test_new_unflagged_skill_fails(self):
        skill = self.repo / ".github/skills/probe/SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text("---\nname: probe\ndescription: probe\n---\nbody\n")
        git(self.repo, "add", "-A")
        self.assertFails(self.run_script("--check"), ".github/skills/probe/SKILL.md")

    def test_verified_without_version_fails(self):
        self.edit_harnesses(lambda rows: self.first_verified(rows)["verified"].pop("version"))
        self.assertFails(self.run_script("--check"), "verified needs")

    def test_verified_with_placeholder_fails(self):
        for value in ("n/a", "not recorded", "unknown", "-"):
            with self.subTest(value=value):
                git(self.repo, "checkout", "-q", "--", HARNESSES)
                self.edit_harnesses(lambda rows: self.first_verified(rows)["verified"].update(version=value))
                self.assertFails(self.run_script("--check"), "placeholder")

    def test_verified_date_not_iso_fails(self):
        self.edit_harnesses(lambda rows: self.first_verified(rows)["verified"].update(date="19/12/2026"))
        self.assertFails(self.run_script("--check"), "verified.date must be YYYY-MM-DD")

    def test_html_comment_in_guide_fails(self):
        self.edit("docs/connect-a-client.md", "\n", "\n<!-- note -->\n")
        self.assertFails(self.run_script("--check"), "must not contain HTML comments")
        self.assertFails(self.run_script(), "must not contain HTML comments")

    def test_guide_has_no_html_comment(self):
        self.assertNotIn("<!--", (self.repo / "docs/connect-a-client.md").read_text(encoding="utf-8"))

    def test_unknown_oauth_status_fails(self):
        self.edit_harnesses(lambda rows: rows[0].update(oauth="works"))
        self.assertFails(self.run_script("--check"), "oauth must be one of")

    def test_hand_edited_table_fails(self):
        self.edit("docs/connect-a-client.md", "| Hosted, nothing to update |", "| Hosted |")
        self.assertFails(self.run_script("--check"), "docs/connect-a-client.md")


if __name__ == "__main__":
    unittest.main(verbosity=1)
