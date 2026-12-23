#!/usr/bin/env python3
"""Build every Outeredge package file from plugins/outeredge, or check that they match.

plugins/outeredge/plugin.json is the source of the plugin name, version and description.
This script copies them into the Claude manifests, renders the client table in
docs/connect-a-client.md from docs/harnesses.json, then syncs README.md and rebuilds
skills/outeredge.zip and skills/outeredge-plugin.zip (the portable plugin for ChatGPT: plugin.json,
mcp.json and skills/ at the top level). --check changes nothing and fails on any stale file.
--bump-base REF fails when plugins/outeredge changed since REF without a higher version:
Claude Code and other clients compare the version, so an unchanged one ships nothing.
"""
import argparse
import io
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
PLUGIN = "plugins/outeredge"
GUIDE = root / "docs/connect-a-client.md"
# Markdown comments, not HTML comments: Platform mirrors the guide byte for byte and its docs-bundle
# validator rejects raw HTML (ERR_RAW_HTML). They render as nothing on GitHub and in the docs site.
TABLE_START = "[//]: # (BEGIN CLIENT-TABLE, generated from docs/harnesses.json by scripts/build-packages.py)\n"
TABLE_END = "[//]: # (END CLIENT-TABLE)"
SKILL_ONE_LINER = "DISABLE_TELEMETRY=1 npx skills add outeredge-sh/outeredge --skill outeredge"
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
        name = row.get("client", "?")
        anchor = row.get("anchor")
        if not isinstance(anchor, str) or not re.fullmatch(r"#[a-z0-9-]+", anchor):
            raise SystemExit(f"{name}: anchor must be a GitHub anchor like #chatgpt, got {anchor!r}")
        official = row.get("official_link")
        if not isinstance(official, str) or not official.startswith("https://"):
            raise SystemExit(f"{name}: official_link must be an https URL, got {official!r}")
        if row.get("route") not in ("plugin", "skills.sh"):
            raise SystemExit(f"{name}: route must be plugin or skills.sh, got {row.get('route')!r}")
        status = row.get("oauth")
        if status not in OAUTH:
            raise SystemExit(f"{name}: oauth must be one of {sorted(OAUTH)}, got {status!r}")
        proof = row.get("verified")
        if status == "verified":
            if not proof or not all(str(proof.get(k, "")).strip() for k in ("date", "version", "evidence")):
                raise SystemExit(f"{name}: verified needs verified.date, verified.version and verified.evidence")
            for key in ("version", "evidence"):
                if PLACEHOLDER.search(str(proof[key])):
                    raise SystemExit(f"{name}: verified.{key} is a placeholder ({proof[key]!r}); record the real value or use documented")
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", proof["date"]):
                raise SystemExit(f"{name}: verified.date must be YYYY-MM-DD")
            oauth, last = f"Verified ({proof['version']})", proof["date"]
        else:
            if proof:
                raise SystemExit(f"{name}: verified block is only allowed when oauth is verified")
            oauth, last = OAUTH[status], "Not yet"
        if row.get("in_table", True):
            lines.append("| " + " | ".join(cell(v) for v in (row["client"], row["install"], row["update"], oauth, last)) + " |")
    return "\n".join(lines) + "\n"


def github_anchor(heading):
    """Approximate GitHub's heading anchor: lowercase, drop punctuation, spaces to hyphens."""
    slug = re.sub(r"[^\w\s-]", "", heading.strip().lower())
    return "#" + re.sub(r"\s+", "-", slug)


def validate_guide_structure(text):
    """Enforce docs/guide-template.md across every harness section in docs/connect-a-client.md."""
    seen_slugs = {}
    for line in text.splitlines():
        match = re.match(r"^#{2,6}\s+(.+?)\s*$", line)
        if not match:
            continue
        slug = github_anchor(match.group(1))[1:]
        if slug in seen_slugs:
            raise SystemExit(
                f"Duplicate heading slug {slug!r} in docs/connect-a-client.md ({seen_slugs[slug]!r} and {match.group(1)!r}): "
                "Platform mirrors this guide and its renderer requires unique heading slugs; make the heading harness-specific"
            )
        seen_slugs[slug] = match.group(1)
    if re.search(r"\b3\.0\b", text):
        raise SystemExit("docs/connect-a-client.md must not mention a 3.0 version (the plugin line is 1.0.x)")
    lines = text.splitlines()
    headings = [(i, m.group(1)) for i, line in enumerate(lines) if (m := re.match(r"^##\s+(.+?)\s*$", line))]
    sections = {}
    for pos, (start, title) in enumerate(headings):
        end = headings[pos + 1][0] if pos + 1 < len(headings) else len(lines)
        anchor = github_anchor(title)
        sections.setdefault(anchor, []).append((title, lines[start + 1:end]))
    rows = read_json("docs/harnesses.json")["harnesses"]
    seen_anchors = set()
    for row in rows:
        anchor = row["anchor"]
        if anchor in seen_anchors:
            raise SystemExit(f"docs/harnesses.json has duplicate anchor {anchor}")
        seen_anchors.add(anchor)
        found = sections.get(anchor, [])
        if not found:
            raise SystemExit(f"docs/connect-a-client.md is missing the harness section for {anchor}")
        if len(found) > 1:
            raise SystemExit(f"docs/connect-a-client.md has {len(found)} sections for {anchor}; expected one")
        title, body = found[0]
        section = "\n".join(body)
        where = f"{anchor} ({title})"
        first = next((line.strip() for line in body if line.strip()), "")
        if not first.startswith("**Status:**"):
            raise SystemExit(f"{where}: the first line after the heading must be a **Status:** line")
        if "**Skill/plugin route:**" not in section:
            raise SystemExit(f"{where}: missing **Skill/plugin route:** line")
        if row["route"] == "skills.sh" and SKILL_ONE_LINER not in section:
            raise SystemExit(f"{where}: route is skills.sh but the skills.sh one-liner is missing: {SKILL_ONE_LINER}")
        step_starts = []
        for idx, line in enumerate(body):
            match = re.match(r"^(\d+)\.\s+", line)
            if match:
                step_starts.append((idx, int(match.group(1))))
        steps = []
        for start, _number in step_starts:
            end = len(body)
            for nxt, _ in step_starts:
                if nxt > start:
                    end = min(end, nxt)
            for idx in range(start + 1, end):
                if re.match(r"^#{2,6}\s+", body[idx]):
                    end = min(end, idx)
            steps.append((start, "\n".join(body[start:end])))
        for start, block in steps:
            if "**Expected:**" not in block:
                raise SystemExit(f"{where}: numbered step at line {start + 1} of the section has no **Expected:** result")
        fallback_idx = next((i for i, line in enumerate(body) if re.match(r"^#{3,6}\s+Fallback: API key\b", line, re.I)), None)
        if fallback_idx is None:
            if re.search(r"bearer", section, re.I):
                raise SystemExit(f"{where}: API-key/Bearer route appears without a Fallback heading")
            oauth_steps = steps
        else:
            before = "\n".join(body[:fallback_idx])
            if re.search(r"bearer", before, re.I):
                raise SystemExit(f"{where}: a Bearer header/config appears before the Fallback heading")
            oauth_steps = [(start, block) for start, block in steps if start < fallback_idx]
            if not oauth_steps:
                raise SystemExit(f"{where}: Fallback heading appears before the OAuth steps")
        if len(oauth_steps) < 3:
            raise SystemExit(f"{where}: the OAuth path needs at least 3 numbered steps, found {len(oauth_steps)}")
        if row["route"] == "plugin" and not any(
            re.search(
                r"/plugin install|plugin (?:install|add) \S|plugins install \S|chat-plugin/install|\*\*outeredge\*\* plugin in the list and click \*\*Add\*\*|\*\*Add ZIP file\*\*",
                block.split("\n**Skill/plugin route:**", 1)[0],
            )
            for _, block in oauth_steps
        ):
            raise SystemExit(f"{where}: route is plugin but no numbered OAuth step installs the plugin")
        nonempty = [line.strip() for line in body if line.strip()]
        last = nonempty[-1] if nonempty else ""
        match = re.fullmatch(r"Official documentation: \[([^\]]+)\]\(([^)]+)\)", last)
        if not match:
            raise SystemExit(f"{where}: the final line must be 'Official documentation: [label](url)', got {last!r}")
        if match.group(2) != row["official_link"]:
            raise SystemExit(
                f"{where}: final Official documentation URL {match.group(2)!r} does not match docs/harnesses.json "
                f"official_link {row['official_link']!r}"
            )


def guide_text():
    text = GUIDE.read_text(encoding="utf-8")
    if text.count(TABLE_START) != 1 or text.count(TABLE_END) != 1:
        raise SystemExit("Expected one pair of client-table markers in docs/connect-a-client.md")
    head, rest = text.split(TABLE_START, 1)
    _, tail = rest.split(TABLE_END, 1)
    text = f"{head}{TABLE_START}\n{client_table()}\n{TABLE_END}{tail}"
    html = raw_html(text)
    if html:
        raise SystemExit(
            f"docs/connect-a-client.md must not contain raw HTML ({html!r}): Platform mirrors it and its "
            "docs-bundle validator rejects raw HTML; use Markdown, and [//]: # (...) for a comment"
        )
    validate_guide_structure(text)
    return text


# CommonMark raw HTML, which Platform's docs-bundle validator rejects (marked `html` tokens): an open or
# closing tag, an HTML block start with no closing '>' yet (types 1 and 6: `<div` or `<script` then a
# space or end of line), a comment, a declaration, a processing instruction or CDATA. Autolinks such as
# <https://x> are not HTML. Fenced blocks and code spans are removed first, since code may show tags; a
# code span is matched on one line only, so a stray backtick cannot hide what follows it. The guard fails
# closed: a few things marked does not lex as HTML (an escaped \<br>, a tag in an indented code block, a
# <...> link destination) are refused too; write those differently in the guide.
HTML_BLOCK_TAGS = (
    "address|article|aside|base|basefont|blockquote|body|caption|center|col|colgroup|dd|details|dialog|dir|"
    "div|dl|dt|fieldset|figcaption|figure|footer|form|frame|frameset|h[1-6]|head|header|hr|html|iframe|"
    "legend|li|link|main|menu|menuitem|nav|noframes|ol|optgroup|option|p|param|search|section|summary|"
    "table|tbody|td|tfoot|th|thead|title|tr|track|ul|pre|script|style|textarea"
)
RAW_HTML_RE = re.compile(
    r"""<(?:[A-Za-z][A-Za-z0-9-]*(?:\s(?:[^<>"']|"[^"]*"|'[^']*')*)?/?>|/[A-Za-z][A-Za-z0-9-]*\s*>|!--|![A-Za-z]|\?|!\[CDATA\[)"""
    rf"|</?(?i:{HTML_BLOCK_TAGS})(?=\s|/?>|$)"
)
FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})[^\n]*\n.*?^ {0,3}\1[^\n]*$", re.M | re.S)
CODE_SPAN_RE = re.compile(r"(`+)(?!`)[^\n]+?(?<!`)\1(?!`)")


def raw_html(text):
    """First raw HTML construct outside code in a Markdown text, or None."""
    match = RAW_HTML_RE.search(CODE_SPAN_RE.sub("", FENCE_RE.sub("", text)))
    return match.group(0) if match else None


def internal_skills():
    """Every SKILL.md outside the plugin is repo tooling: it must carry metadata.internal so that
    `npx skills add outeredge-sh/outeredge` offers users only the Outeredge skill."""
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


def plain_frontmatter():
    """Strict YAML loaders such as the skills CLI skip a SKILL.md whose plain (unquoted) frontmatter
    value holds ': ' or ' #'. Lenient clients still load it, so this fails here instead."""
    listed = subprocess.run(["git", "ls-files", "*SKILL.md"], cwd=root, check=True, capture_output=True, text=True)
    bad = []
    for path in listed.stdout.split():
        text = (root / path).read_text(encoding="utf-8")
        front = text.split("\n---\n", 1)[0] if text.startswith("---\n") else ""
        for line in front.splitlines()[1:]:
            key, sep, value = line.partition(": ")
            value = value.strip()
            if sep and value and value[0] not in "\"'|>" and (": " in value or " #" in value):
                bad.append(f"{path} ({key.strip()})")
    if bad:
        raise SystemExit("Quote or reword these frontmatter values, which strict YAML rejects: " + ", ".join(bad))


# One-time version resets the bump check accepts. PROGRAM-69: the operator ruled that the plugin starts its
# public line at 1.0.0; nobody had installed 3.0.x. Any later change must raise the version above the reset.
RESETS = {("3.0.1", "1.0.0")}

# Versions merged to main ahead of their release, whose PRs may still change the plugin under the same version
# until the release tag outeredge-v<version> exists. PROGRAM-95: 1.1.0 merged before the org rename and is
# released once, after the rename PRs land; the tag closes the exception on its own.
UNRELEASED = {"1.1.0"}


def released(version):
    return subprocess.run(
        ["git", "rev-parse", "-q", "--verify", f"refs/tags/outeredge-v{version}"], cwd=root, capture_output=True,
    ).returncode == 0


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
    if new == old and new in UNRELEASED and not released(new):
        print(f"{new} is not released yet (no outeredge-v{new} tag, see UNRELEASED): covers {len(changed)} changed plugin files")
        return
    if parse_version(new) <= parse_version(old):
        raise SystemExit(
            f"{PLUGIN} changed since {base} ({len(changed)} files) but its version is {new}, not higher than {old}: "
            f"bump the version in {PLUGIN}/plugin.json and run python3 scripts/build-packages.py"
        )
    print(f"version bump {old} -> {new} covers {len(changed)} changed plugin files")


PLUGIN_ZIP = "skills/outeredge-plugin.zip"


def plugin_zip_bytes():
    """The portable plugin ZIP: plugin.json, mcp.json and skills/ from plugins/outeredge, nothing else.

    Same input, same bytes: sorted entries, fixed date, stored, fixed permissions."""
    base = root / PLUGIN
    listed = subprocess.run(["git", "ls-files", "-z", f"{PLUGIN}/skills"], cwd=root, check=True, capture_output=True, text=True)
    files = [base / "plugin.json", base / "mcp.json"]
    files += [root / name for name in listed.stdout.split("\0") if name]
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as z:
        for f in sorted(files, key=lambda f: f.relative_to(base).as_posix()):
            info = zipfile.ZipInfo(f.relative_to(base).as_posix(), date_time=(1980, 1, 1, 0, 0, 0))
            info.external_attr = 0o644 << 16
            z.writestr(info, f.read_bytes())
    return buffer.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="change nothing; fail if any generated file is stale")
    parser.add_argument("--bump-base", metavar="REF", help="fail if the plugin changed since REF without a higher version")
    args = parser.parse_args()
    if args.bump_base:
        bump_check(args.bump_base)
        return
    internal_skills()
    plain_frontmatter()
    expected = manifests()
    expected["docs/connect-a-client.md"] = guide_text()
    stale = [path for path, text in expected.items() if (root / path).read_text(encoding="utf-8") != text]
    plugin_zip = plugin_zip_bytes()
    zip_path = root / PLUGIN_ZIP
    if not zip_path.exists() or zip_path.read_bytes() != plugin_zip:
        stale.append(PLUGIN_ZIP)
    if args.check:
        if stale:
            raise SystemExit(f"Stale generated files: {', '.join(stale)}. Run python3 scripts/build-packages.py")
        print(f"package files match {PLUGIN} ({read_json(f'{PLUGIN}/plugin.json')['version']})")
        return
    for path in stale:
        if path == PLUGIN_ZIP:
            zip_path.write_bytes(plugin_zip)
        else:
            (root / path).write_text(expected[path], encoding="utf-8")
        print(f"wrote {path}")
    subprocess.run([sys.executable, "scripts/sync-connection-guide.py"], cwd=root, check=True)
    subprocess.run(["bash", "scripts/build-skill.sh"], cwd=root, check=True)


if __name__ == "__main__":
    main()
