#!/usr/bin/env python3
"""Build/check the clean Agent Plugins archive, without native host manifests."""
import argparse
import io
from pathlib import Path
import zipfile

root = Path(__file__).resolve().parents[1]
source = root / "plugins/outeredge"
target = root / "dist/outeredge-agent-plugin.zip"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--check", action="store_true")
args = parser.parse_args()

manifests = [source / "plugin.json", source / "mcp.json"]
for manifest in manifests:
    if not manifest.is_file():
        raise SystemExit(f"Missing package manifest: {manifest.name}")
# This package contains Markdown skill content only. Do not copy caches,
# checkout files, or other incidental material into the public archive.
skills = [p for p in (source / "skills").rglob("*.md") if p.is_file()]
if not skills or not (source / "skills/outeredge/SKILL.md").is_file():
    raise SystemExit("Missing Outeredge skill")
files = sorted([*manifests, *skills])

buffer = io.BytesIO()
with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as archive:
    for path in files:
        relative = path.relative_to(source)
        if path.is_symlink() or path.resolve() != source / relative or any(
            part.startswith(".") for part in relative.parts
        ):
            raise SystemExit(f"Unexpected package path: {relative}")
        entry = zipfile.ZipInfo(f"outeredge/{relative.as_posix()}", (1980, 1, 1, 0, 0, 0))
        entry.create_system = 3
        entry.external_attr = 0o100644 << 16
        archive.writestr(entry, path.read_bytes())

data = buffer.getvalue()
if args.check:
    if not target.is_file() or target.read_bytes() != data:
        raise SystemExit("Portable plugin archive is stale: run scripts/build-portable-plugin.py")
else:
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
