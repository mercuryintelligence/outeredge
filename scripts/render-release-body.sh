#!/usr/bin/env bash
set -euo pipefail
# Render the GitHub Release body from a platform corpus note
# (release-notes/plugins/<id>.md: YAML frontmatter + prose).
# The note is the only authored text; this script adds the fixed
# "How to update" and "Links" blocks and drops all frontmatter (incl. `source`).
# "How to update" links this release, which a corpus note may not do, so it
# replaces the note's own paragraph that starts with "**How to update.**".
#   render-release-body.sh <note.md>           body to stdout
#   render-release-body.sh --title <note.md>   frontmatter title to stdout
mode=body
if [ "${1:-}" = "--title" ]; then mode=title; shift; fi
note="${1:-}"
[ -f "$note" ] || { echo "usage: $0 [--title] <corpus-note.md>" >&2; exit 2; }
[ "$(head -n1 "$note")" = "---" ] || { echo "$note: missing frontmatter" >&2; exit 1; }

if [ "$mode" = title ]; then
  title=$(awk 'NR>1 && /^---$/{exit} NR>1 && /^title:/{sub(/^title:[ \t]*/,""); gsub(/^"|"$/,""); print; exit}' "$note")
  [ -n "$title" ] || { echo "$note: no title in frontmatter" >&2; exit 1; }
  printf '%s\n' "$title"
  exit 0
fi

# Prose = everything after the closing frontmatter fence; note-relative docs routes become public URLs.
prose=$(awk 'c>=2{print} /^---$/ && c<2{c++}' "$note" | sed 's#](/docs/#](https://docs.outeredge.sh/docs/#g' \
  | awk '/^\*\*How to update\.\*\*/{skip=1} !skip{print} /^[[:space:]]*$/{skip=0}')
tag=$(awk 'NR>1 && /^---$/{exit} /^[ \t]+tag:/{print $2; exit}' "$note")
[[ "$tag" =~ ^outeredge-v[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "$note: source.tag must be outeredge-vX.Y.Z" >&2; exit 1; }
[ -n "${prose//[[:space:]]/}" ] || { echo "$note: empty note body" >&2; exit 1; }

cat <<BODY
## How to update

- Use the plugin update of your own client: [the steps for each client](https://docs.outeredge.sh/docs/platform-clients). New here? The same page shows how to install and sign in.
- If you installed only the skill, replace its folder with the one from \`outeredge.zip\` below.
- Or give your agent this prompt:

\`\`\`text
Update my Outeredge plugin to ${tag#outeredge-v}: https://github.com/outeredge-sh/outeredge/releases/tag/${tag}
Use the plugin update of this client. If only the skill is installed, replace its folder with the outeredge folder from outeredge.zip in that release. Then tell me what you changed and if I must restart.
\`\`\`

Then restart your client.

## What's new
${prose}

## Links

- [Outeredge docs](https://docs.outeredge.sh)
- [Outeredge website](https://outeredge.sh)
BODY
