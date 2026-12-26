#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
body=$(bash scripts/render-release-body.sh scripts/fixtures/plugin-note.md)
title=$(bash scripts/render-release-body.sh --title scripts/fixtures/plugin-note.md)
has() { grep -qF -- "$1" <<<"$body" || { echo "FAIL: body lacks: $1" >&2; exit 1; }; }
lacks() { ! grep -qE -- "$1" <<<"$body" || { echo "FAIL: body contains: $1" >&2; exit 1; }; }
has 'https://docs.outeredge.sh/docs/platform-clients'
has 'https://docs.outeredge.sh/docs/'
has 'https://outeredge.sh'
has 'https://github.com/outeredge-sh/outeredge/releases/tag/outeredge-v0.4.0'
has 'replace its folder with the one from `outeredge.zip` below'
has 'The regime view now shows how each measure'
lacks 'This paragraph of the note is replaced'
[ "$(head -n1 <<<"$body")" = "## How to update" ] || { echo "FAIL: the update steps are not at the top" >&2; exit 1; }
lacks 'docs.mercuryintelligence.net|mercury@mercury'
lacks '^---$'
lacks '^(source|product|kind|highlight|summary|date|version|bundle|range|repo|tag):'
lacks '\]\(/docs/'
[ -n "$title" ] || { echo "FAIL: empty title" >&2; exit 1; }

# The update link needs the tag of this release line.
other=$(mktemp)
trap 'rm -f "$other"' EXIT
sed 's/tag: outeredge-v/tag: v/' scripts/fixtures/plugin-note.md > "$other"
if err=$(bash scripts/render-release-body.sh "$other" 2>&1 >/dev/null) || ! grep -qF 'source.tag must be' <<<"$err"; then
  echo "FAIL: a note with another tag is not refused: $err" >&2; exit 1
fi

# (*) markers and the footnote pass through the note body unchanged.
fbody=$(bash scripts/render-release-body.sh scripts/fixtures/plugin-note-footnote.md)
for want in 'Desktop skill support (*) arrives later.' '(*) This feature is coming and is not available yet.'; do
  grep -qF -- "$want" <<<"$fbody" || { echo "FAIL: footnote body lacks: $want" >&2; exit 1; }
done
echo "render-release-body: ok"
