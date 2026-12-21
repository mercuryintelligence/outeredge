#!/usr/bin/env python3
"""Build every Outeredge package file from plugins/outeredge, or check that they match.

plugins/outeredge/plugin.json is the source of the plugin name, version and description.
This script copies them into the Claude manifests, renders the client table in
docs/connect-a-client.md from docs/harnesses.json, then syncs README.md and rebuilds
skills/outeredge.zip. --check changes nothing and fails on any stale file.
--bump-base REF fails when plugins/outeredge changed since REF without a higher version:
Claude Code and other clients compare the version, so an unchanged one ships nothing.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
PLUGIN = "plugins/outeredge"
GUIDE = root / "docs/connect-a-client.md"
# Markdown comments, not HTML comments: Platform mirrors the guide byte for byte and its docs-bundle
# validator rejects raw HTML (ERR_RAW_HTML). They render as nothing on GitHub and in the docs site.
TABLE_START = "[//]: # (BEGIN CLIENT-TABLE, generated from docs/harnesses.json by scripts/build-packages.py)\n"
TABLE_END = "[//]: # (END CLIENT-TABLE)"
PLACEHOLDER = re.compile(r"\b(n/?a|not recorded|unknown|unrecorded|tbd|todo|none)\b|^\W*$", re.I)
OAUTH = {
    "verified": "Verified",
    "documented": "Supported by the client, not yet verified with Outeredge",
    "varies": "Depends on the client",
    "unsupported": "Not supported",
    "api-key-only": "API key only",
}


def read_json(path):
    return json.loads((root / path).read_text(encoding="utf-8"))


def dump_json(data):
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def parse_version(text):
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", text or "")
    if not match:
        raise SystemExit(f"plugin version must be MAJOR.MINOR.PATCH, got {text!r}")
    return tuple(int(part) for part in match.groups())


def manifests():
    """Return {path: expected text} for the manifests derived from the canonical plugin.json."""
    source = read_json(f"{PLUGIN}/plugin.json")
    parse_version(source.get("version"))
    claude = read_json(f"{PLUGIN}/.claude-plugin/plugin.json")
    for key in ("name", "version", "author", "homepage", "repository", "license", "keywords"):
        claude[key] = source[key]
    market = read_json(".claude-plugin/marketplace.json")
    entry = market["plugins"][0]
    entry["version"] = source["version"]
    return {
        f"{PLUGIN}/.claude-plugin/plugin.json": dump_json(claude),
        ".claude-plugin/marketplace.json": dump_json(market),
    }


def cell(text):
    if "|" in text.replace("\\|", "") or "\n" in text:
        raise SystemExit(f"table cell must not contain | or a newline: {text!r}")
    return text


def client_table():
    rows = read_json("docs/harnesses.json")["harnesses"]
    lines = [
        "| Client | Install | Update | OAuth sign-in | Last verified |",
        "| --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        status = row.get("oauth")
        if status not in OAUTH:
            raise SystemExit(f"{row.get('client')}: oauth must be one of {sorted(OAUTH)}, got {status!r}")
        proof = row.get("verified")
        if status == "verified":
            if not proof or not all(str(proof.get(k, "")).strip() for k in ("date", "version", "evidence")):
                raise SystemExit(f"{row['client']}: verified needs verified.date, verified.version and verified.evidence")
            for key in ("version", "evidence"):
                if PLACEHOLDER.search(str(proof[key])):
                    raise SystemExit(f"{row['client']}: verified.{key} is a placeholder ({proof[key]!r}); record the real value or use documented")
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", proof["date"]):
                raise SystemExit(f"{row['client']}: verified.date must be YYYY-MM-DD")
            oauth, last = f"Verified ({proof['version']})", proof["date"]
        else:
            if proof:
                raise SystemExit(f"{row['client']}: verified block is only allowed when oauth is verified")
            oauth, last = OAUTH[status], "Not yet"
        lines.append("| " + " | ".join(cell(v) for v in (row["client"], row["install"], row["update"], oauth, last)) + " |")
    return "\n".join(lines) + "\n"


def guide_text():
    text = GUIDE.read_text(encoding="utf-8")
    if text.count(TABLE_START) != 1 or text.count(TABLE_END) != 1:
        raise SystemExit("Expected one pair of client-table markers in docs/connect-a-client.md")
    head, rest = text.split(TABLE_START, 1)
    _, tail = rest.split(TABLE_END, 1)
    text = f"{head}{TABLE_START}\n{client_table()}\n{TABLE_END}{tail}"
    if "<!--" in text:
        raise SystemExit(
            "docs/connect-a-client.md must not contain HTML comments (<!--): Platform mirrors it and its "
            "docs-bundle validator rejects raw HTML; use a Markdown comment, [//]: # (...)"
        )
    return text


def internal_skills():
    """Every SKILL.md outside the plugin is repo tooling: it must carry metadata.internal so that
    `npx skills add mercuryintelligence/outeredge` offers users only the Outeredge skill."""
    listed = subprocess.run(["git", "ls-files", "*SKILL.md"], cwd=root, check=True, capture_output=True, text=True)
    missing = []
    for path in listed.stdout.split():
        if path.startswith(f"{PLUGIN}/skills/"):
            continue
        text = (root / path).read_text(encoding="utf-8")
        front = text.split("\n---\n", 1)[0] if text.startswith("---\n") else ""
        if not re.search(r"^metadata:\n  internal: true$", front, re.M):
            missing.append(path)
    if missing:
        raise SystemExit("Add 'metadata:\\n  internal: true' to the frontmatter of: " + ", ".join(missing))


# One-time version resets the bump check accepts. PROGRAM-69: the operator ruled that the plugin starts its
# public line at 1.0.0; nobody had installed 3.0.x. Any later change must raise the version above the reset.
RESETS = {("3.0.1", "1.0.0")}


def bump_check(base):
    changed = subprocess.run(
        ["git", "diff", "--name-only", f"{base}...HEAD", "--", PLUGIN],
        cwd=root, check=True, capture_output=True, text=True,
    ).stdout.split()
    if not changed:
        print(f"{PLUGIN} unchanged since {base}: no version bump needed")
        return
    old = json.loads(subprocess.run(
        ["git", "show", f"{base}:{PLUGIN}/plugin.json"], cwd=root, check=True, capture_output=True, text=True,
    ).stdout)["version"]
    new = read_json(f"{PLUGIN}/plugin.json")["version"]
    if (old, new) in RESETS:
        print(f"version reset {old} -> {new} (allowed once, see RESETS) covers {len(changed)} changed plugin files")
        return
    if parse_version(new) <= parse_version(old):
        raise SystemExit(
            f"{PLUGIN} changed since {base} ({len(changed)} files) but its version is {new}, not higher than {old}: "
            f"bump the version in {PLUGIN}/plugin.json and run python3 scripts/build-packages.py"
        )
    print(f"version bump {old} -> {new} covers {len(changed)} changed plugin files")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="change nothing; fail if any generated file is stale")
    parser.add_argument("--bump-base", metavar="REF", help="fail if the plugin changed since REF without a higher version")
    args = parser.parse_args()
    if args.bump_base:
        bump_check(args.bump_base)
        return
    internal_skills()
    expected = manifests()
    expected["docs/connect-a-client.md"] = guide_text()
    stale = [path for path, text in expected.items() if (root / path).read_text(encoding="utf-8") != text]
    if args.check:
        if stale:
            raise SystemExit(f"Stale generated files: {', '.join(stale)}. Run python3 scripts/build-packages.py")
        print(f"package files match {PLUGIN} ({read_json(f'{PLUGIN}/plugin.json')['version']})")
        return
    for path in stale:
        (root / path).write_text(expected[path], encoding="utf-8")
        print(f"wrote {path}")
    subprocess.run([sys.executable, "scripts/sync-connection-guide.py"], cwd=root, check=True)
    subprocess.run(["bash", "scripts/build-skill.sh"], cwd=root, check=True)


if __name__ == "__main__":
    main()
