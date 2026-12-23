#!/usr/bin/env python3
"""Regression tests for scripts/build-packages.py: every gate must fail on bad input and pass on good input.

Each test copies the working tree into a temporary git repository, commits it as the base,
changes something, and runs the real script there.
"""
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN_JSON = "plugins/outeredge/plugin.json"
HARNESSES = "docs/harnesses.json"
GUIDE = "docs/connect-a-client.md"
sys.dont_write_bytecode = True  # importing the script must not leave a __pycache__ in the repo
_SPEC = importlib.util.spec_from_file_location("build_packages", ROOT / "scripts/build-packages.py")
BUILD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(BUILD)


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
        self.base = self.rebase_at("1.0.1")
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

    def test_unreleased_version_may_change_until_tagged(self):
        self.rebase_at("1.0.1")
        base = self.rebase_at("1.1.0")
        self.edit("plugins/outeredge/skills/outeredge/SKILL.md", "\n", "\n\n")
        self.commit()
        result = self.run_script("--bump-base", base)
        self.assertPasses(result)
        self.assertIn("1.1.0 is not released yet", result.stdout)
        git(self.repo, "tag", "outeredge-v1.1.0", base)
        self.assertFails(self.run_script("--bump-base", base), "not higher than")

    def test_unlisted_version_needs_bump_without_tag(self):
        base = self.rebase_at("1.2.0")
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

    def test_colon_in_plain_frontmatter_value_fails(self):
        self.edit("plugins/outeredge/skills/outeredge/SKILL.md", "description: ", 'description: Also handles "Set up": optional, ')
        self.assertFails(self.run_script("--check"), "strict YAML")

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

    def test_raw_html_in_guide_fails(self):
        for html in ("<!-- note -->", "<br>", "<details>", '<a href="x">', "</div>", "<!DOCTYPE html>", "<?php ?>"):
            with self.subTest(html=html):
                self.edit("docs/connect-a-client.md", "\n", f"\n{html}\n")
                self.assertFails(self.run_script("--check"), "must not contain raw HTML")
                self.assertFails(self.run_script(), "must not contain raw HTML")
                subprocess.run(["git", "checkout", "--", "docs/connect-a-client.md"], cwd=self.repo, check=True)

    def test_raw_html_detection(self):
        raw_html = BUILD.raw_html
        self.assertIsNone(raw_html("See <https://mcp.outeredge.sh/mcp> and <me@example.com>.\n"))
        self.assertIsNone(raw_html("Run `echo <tag>` or:\n\n```sh\ncat <<EOF\n<b>x</b>\nEOF\n```\n"))
        self.assertIsNone(raw_html("a < b and 2<3, [//]: # (comment)\n"))
        self.assertEqual(raw_html("x <br/> y"), "<br/>")
        self.assertEqual(raw_html("x <span class='a'>y"), "<span class='a'>")
        # outeredge#154 review: a stray backtick must not hide HTML in a later paragraph,
        # and an HTML block start with no '>' is still HTML.
        self.assertEqual(raw_html("Use ` to quote.\n\n<div>raw</div>\n\nAnother ` here.\n"), "<div>")
        self.assertEqual(raw_html("a ` b\n\nc <br> d\n\ne ` f"), "<br>")
        self.assertEqual(raw_html("para\n\n<div\nclass=x\n"), "<div")
        self.assertEqual(raw_html("para\n\n<script\nalert(1)\n"), "<script")
        self.assertEqual(raw_html("para\n\n<DIV"), "<DIV")
        self.assertIsNone(raw_html("A `span` is code: `<div>`, and so is ``a ` <b> span``.\n"))
        # Second review: a stray backtick must not hide HTML across any block boundary either,
        # so a span is matched on one line only (a span across a soft break is scanned: fails closed).
        for text in ("# H `\n<div>x</div>\n`", "- a `\n- <br>\n`", "a `\n\n---\n<br> `",
                     "| a ` |\n| <br> ` |", "a `\n===\n<br> `", "> a `\n>\n> <br> `"):
            with self.subTest(text=text):
                self.assertIsNotNone(raw_html(text))
        self.assertEqual(raw_html('x <img alt="<" src=x> y'), '<img alt="<" src=x>')

    def test_guide_has_no_raw_html(self):
        self.assertIsNone(BUILD.raw_html((self.repo / "docs/connect-a-client.md").read_text(encoding="utf-8")))

    def test_unknown_oauth_status_fails(self):
        self.edit_harnesses(lambda rows: rows[0].update(oauth="works"))
        self.assertFails(self.run_script("--check"), "oauth must be one of")

    def test_hand_edited_table_fails(self):
        self.edit("docs/connect-a-client.md", "| Hosted, nothing to update |", "| Hosted |")
        self.assertFails(self.run_script("--check"), "docs/connect-a-client.md")

    def test_guide_missing_section_fails(self):
        self.edit(GUIDE, "## Pi\n", "## Pi (removed)\n")
        self.assertFails(self.run_script("--check"), "missing the harness section for #pi")
        self.assertFails(self.run_script(), "missing the harness section for #pi")

    def test_guide_duplicate_section_fails(self):
        path = self.repo / GUIDE
        path.write_text(path.read_text(encoding="utf-8") + "\n## Grok web\n\n**Status:** duplicate.\n", encoding="utf-8")
        self.assertFails(self.run_script("--check"), "Duplicate heading slug 'grok-web'")

    def test_guide_step_without_expected_fails(self):
        self.edit(GUIDE, "**Expected:** the Outeredge connector shows as connected.\n5. Open a new conversation", "Expected: the Outeredge connector shows as connected.\n5. Open a new conversation")
        self.assertFails(self.run_script("--check"), "has no **Expected:**")
        self.assertFails(self.run_script(), "has no **Expected:**")

    def test_guide_fewer_than_three_oauth_steps_fails(self):
        self.edit(
            GUIDE,
            "2. Sign in with OAuth: run `pi mcp login outeredge` (or inside an interactive Pi session run `/mcp login outeredge`), then approve the Outeredge sign-in in the browser. **Expected:** Pi stores the OAuth credentials and the server shows as connected.\n3. Run `pi mcp list`. **Expected:** `outeredge` is listed with its tools and no errors.\n",
            "",
        )
        self.assertFails(self.run_script("--check"), "OAuth path needs at least 3 numbered steps")

    def test_guide_fallback_before_oauth_fails(self):
        status = "**Status:** Verified for sign-in and reads (grok.com, hosted; 2026-12-21; PROGRAM-29 seq35, and an earlier pass on 2026-12-20, PROGRAM-95 seq55). Grok web is hosted and shows no client version, so the date identifies the build. Token renewal is not yet verified."
        self.edit(GUIDE, status, status + "\n\n### Fallback: API key\n\nEarly fallback.\n")
        self.assertFails(self.run_script("--check"), "Fallback heading appears before the OAuth steps")

    def test_guide_bearer_before_fallback_fails(self):
        status = "**Status:** Supported by the client, not yet verified with Outeredge (operator walk-through of the plugin route reported 2026-12-23, PROGRAM-80; client version not recorded)."
        self.edit(GUIDE, status, status + "\n\nUse an Authorization: Bearer token here.\n")
        self.assertFails(self.run_script("--check"), "Bearer header/config appears before the Fallback heading")

    def test_guide_wrong_official_link_fails(self):
        self.edit(GUIDE, "Official documentation: [Pi: MCP servers](https://docs.earendil.com/pi/latest/mcp)", "Official documentation: [Pi: MCP servers](https://example.com/pi-mcp)")
        self.assertFails(self.run_script("--check"), "does not match docs/harnesses.json official_link")

    def test_guide_missing_official_line_fails(self):
        self.edit(GUIDE, "Official documentation: [Grok: Connectors](https://docs.grok.com/grok/connectors)\n", "")
        self.assertFails(self.run_script("--check"), "final line must be 'Official documentation: [label](url)'")

    def test_guide_mentions_3_0_fails(self):
        self.edit(GUIDE, "# Connect a client\n", "# Connect a client\n\nPlugin 3.0.0 is old.\n")
        self.assertFails(self.run_script("--check"), "must not mention a 3.0 version")
        self.assertFails(self.run_script(), "must not mention a 3.0 version")

    def test_guide_missing_status_line_fails(self):
        self.edit(GUIDE, "**Status:** Supported by the client, not yet verified with Outeredge.\n\nAntigravity CLI (`agy`) replaces", "Antigravity CLI (`agy`) replaces")
        self.assertFails(self.run_script("--check"), "must be a **Status:** line")

    def test_guide_missing_skill_route_fails(self):
        self.edit(GUIDE, "**Skill/plugin route:** no plugin format; install the Outeredge skill with `DISABLE_TELEMETRY=1 npx skills add outeredge-sh/outeredge --skill outeredge`.\n", "")
        self.assertFails(self.run_script("--check"), "missing **Skill/plugin route:**")

    def test_guide_duplicate_heading_slug_fails(self):
        self.edit(GUIDE, "### Fallback: API key (Pi)", "### Fallback: API key (Claude)")
        self.assertFails(self.run_script("--check"), "Duplicate heading slug 'fallback-api-key-claude'")
        self.assertFails(self.run_script(), "Duplicate heading slug 'fallback-api-key-claude'")

    def test_plugin_zip_content(self):
        with zipfile.ZipFile(ROOT / "skills/outeredge-plugin.zip") as z:
            names = z.namelist()
            self.assertEqual(names, sorted(names))
            self.assertEqual({n.split("/")[0] for n in names}, {"plugin.json", "mcp.json", "skills"})
            self.assertTrue(all(n in ("plugin.json", "mcp.json") or n.startswith("skills/outeredge/") for n in names))
            manifest = json.loads((ROOT / PLUGIN_JSON).read_text())
            self.assertEqual(json.loads(z.read("plugin.json"))["version"], manifest["version"])
            secret = re.compile(rb"BEGIN [A-Z ]*PRIVATE KEY|sk-[A-Za-z0-9]{20,}|gh[pousr]_[A-Za-z0-9]{20,}|eyJ[A-Za-z0-9_-]{20,}\.")
            for n in names:
                self.assertIsNone(secret.search(z.read(n)), n)

    def test_plugin_zip_stale_fails_and_rebuild_is_identical(self):
        self.edit("plugins/outeredge/skills/outeredge/SKILL.md", "## Operating Rules", "## Operating Rules\n\nChanged.")
        self.assertFails(self.run_script("--check"), "skills/outeredge-plugin.zip")
        self.assertEqual(self.run_script().returncode, 0)
        first = (self.repo / "skills/outeredge-plugin.zip").read_bytes()
        self.assertEqual(self.run_script().returncode, 0)
        self.assertEqual((self.repo / "skills/outeredge-plugin.zip").read_bytes(), first)

    def test_claude_plugin_route_needs_the_add_plugin_step(self):
        self.edit(GUIDE, "3. Open the **outeredge** plugin in the list and click **Add**.", "3. Look at the marketplace.")
        self.assertFails(self.run_script("--check"), "route is plugin but no numbered OAuth step installs the plugin")

    def test_plugin_zip_ignores_untracked_files(self):
        (self.repo / "plugins/outeredge/skills/outeredge/stray.pyc").write_bytes(b"x")
        self.assertPasses(self.run_script("--check"))

    def test_bearer_under_connector_fallback_fails(self):
        self.edit(GUIDE, "### Fallback: connector without the plugin (Claude)\n", "### Fallback: connector without the plugin (Claude)\n\nSend an Authorization: Bearer header.\n")
        self.assertFails(self.run_script("--check"), "Bearer header/config appears before the Fallback heading")

    def test_guide_plugin_route_without_install_step_fails(self):
        self.edit(
            GUIDE,
            "1. Install the plugin: run `copilot plugin marketplace add outeredge-sh/outeredge`, then `copilot plugin install outeredge@outeredge`. **Expected:** `copilot plugin list` shows `outeredge@outeredge`.\n",
            "",
        )
        self.assertFails(self.run_script("--check"), "no numbered OAuth step installs the plugin")
        self.assertFails(self.run_script(), "no numbered OAuth step installs the plugin")


if __name__ == "__main__":
    unittest.main(verbosity=1)
