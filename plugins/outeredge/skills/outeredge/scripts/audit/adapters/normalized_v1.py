"""normalized-v1 adapter for the offline Outeredge usage audit.

The adapter reads only JSONL records of the normalized v1 event format and a local
catalogue snapshot. It never reads free text, arguments, transcripts or paths:
unknown keys are discarded while parsing, and errors carry fixed codes only.
"""

from __future__ import annotations

import json
import math
import os
import re
import stat
from datetime import datetime, timedelta, timezone

ADAPTER_NAME = "normalized-v1"
EVENT_VERSION = 1
STATUSES = ("started", "ok", "error", "cancelled", "unknown", "progress")
IGNORED_STATUSES = ("progress",)
MAX_RECORD_BYTES = 65536
MAX_FILES = 1000
MAX_CATALOG_BYTES = 1048576

_ID_RE = re.compile(r"[A-Za-z0-9._:@+-]{1,128}")
_NAME_RE = re.compile(r"[A-Za-z0-9._:@+-]{1,128}")
_PREFIX_RE = re.compile(r"[A-Za-z0-9._:@+-]{0,128}")
_FAMILY_RE = re.compile(r"[A-Za-z0-9._:@+-]{1,128}")
_AT_RE = re.compile(
    r"^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.(\d+))?(Z|[+-]\d{2}:\d{2})$"
)


class AdapterError(Exception):
    """Input or catalogue failure with a fixed, content-free code."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


class RecordError(Exception):
    """A single record could not be normalized; the caller counts the discard."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _strict_json_loads(text):
    def reject_constant(value):
        raise ValueError("non-finite constant")

    return json.loads(text, parse_constant=reject_constant)


def _parse_at(value):
    if not isinstance(value, str) or not value or len(value) > 64:
        raise RecordError("invalid-at")
    match = _AT_RE.fullmatch(value)
    if not match:
        raise RecordError("invalid-at")
    year, month, day, hour, minute, second, fraction, offset = match.groups()
    microsecond = 0
    if fraction:
        microsecond = int((fraction + "000000")[:6])
    if offset == "Z":
        tzinfo = timezone.utc
    else:
        sign = 1 if offset[0] == "+" else -1
        off_hours = int(offset[1:3])
        off_minutes = int(offset[4:6])
        if off_hours > 23 or off_minutes > 59:
            raise RecordError("invalid-at")
        tzinfo = timezone(sign * timedelta(hours=off_hours, minutes=off_minutes))
    try:
        parsed = datetime(
            int(year),
            int(month),
            int(day),
            int(hour),
            int(minute),
            int(second),
            microsecond,
            tzinfo=tzinfo,
        )
    except ValueError:
        raise RecordError("invalid-at")
    return parsed.astimezone(timezone.utc)


def parse_event_object(obj):
    """Return only the whitelisted normalized fields of a v1 event.

    Extra keys (free text, arguments, paths, outputs) are ignored and never
    copied into the returned record.
    """
    if not isinstance(obj, dict):
        raise RecordError("not-object")
    version = obj.get("v")
    if isinstance(version, bool) or not isinstance(version, int) or version != EVENT_VERSION:
        raise RecordError("invalid-version")

    out = {"v": EVENT_VERSION}
    for field, regex in (
        ("source", _ID_RE),
        ("profile", _ID_RE),
        ("session", _ID_RE),
        ("call_id", _ID_RE),
        ("server", _NAME_RE),
        ("tool", _NAME_RE),
    ):
        value = obj.get(field)
        if not isinstance(value, str) or not regex.fullmatch(value):
            raise RecordError("invalid-field")
        out[field] = value

    out["at"] = _parse_at(obj.get("at"))

    status = obj.get("status")
    if not isinstance(status, str) or status not in STATUSES:
        raise RecordError("invalid-status")
    out["status"] = status

    if "duration_ms" in obj:
        duration = obj["duration_ms"]
        if isinstance(duration, bool) or not isinstance(duration, (int, float)):
            raise RecordError("invalid-duration")
        if not math.isfinite(duration) or duration < 0:
            raise RecordError("invalid-duration")
        out["duration_ms"] = duration
    else:
        out["duration_ms"] = None
    return out


def parse_record_bytes(raw):
    """Parse one JSONL record from raw bytes (newline removed)."""
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise RecordError("invalid-utf8")
    try:
        obj = _strict_json_loads(text)
    except Exception:
        raise RecordError("invalid-json")
    try:
        return parse_event_object(obj)
    except RecordError:
        raise
    except Exception:
        raise RecordError("invalid-record")


def _bounded_lines(handle, max_bytes):
    """Yield (line, oversized) streaming without buffering past the cap."""
    while True:
        chunk = handle.readline(max_bytes + 1)
        if not chunk:
            return
        if chunk.endswith(b"\n"):
            line = chunk[:-1]
            if line.endswith(b"\r"):
                line = line[:-1]
            if len(line) <= max_bytes:
                yield line, False
            else:
                yield b"", True
            continue
        if len(chunk) <= max_bytes:
            # Short read without a trailing newline: EOF.
            yield chunk, False
            return
        # Oversized line: drain the rest of the line in bounded chunks.
        while True:
            rest = handle.readline(65536)
            if not rest or rest.endswith(b"\n"):
                break
        yield b"", True


def iter_input_files(input_dir):
    """Return the .jsonl files under input_dir, refusing symlinks and escapes."""
    if isinstance(input_dir, os.PathLike):
        input_dir = os.fspath(input_dir)
    if not isinstance(input_dir, str) or not input_dir or "\x00" in input_dir:
        raise AdapterError("invalid-input")
    try:
        root_stat = os.lstat(input_dir)
    except OSError:
        raise AdapterError("input-unavailable")
    if stat.S_ISLNK(root_stat.st_mode):
        raise AdapterError("symlink-refused")
    if not stat.S_ISDIR(root_stat.st_mode):
        raise AdapterError("input-not-directory")
    root_real = os.path.realpath(input_dir)
    files = []

    def walk(directory):
        try:
            with os.scandir(directory) as entries:
                ordered = sorted(entries, key=lambda entry: entry.name)
                for entry in ordered:
                    if entry.is_symlink():
                        raise AdapterError("symlink-refused")
                    try:
                        entry_stat = entry.stat(follow_symlinks=False)
                    except OSError:
                        raise AdapterError("input-unavailable")
                    if stat.S_ISDIR(entry_stat.st_mode):
                        walk(entry.path)
                    elif stat.S_ISREG(entry_stat.st_mode):
                        if not entry.name.endswith(".jsonl"):
                            continue
                        resolved = os.path.realpath(entry.path)
                        if resolved == root_real or not resolved.startswith(root_real + os.sep):
                            raise AdapterError("path-outside-input")
                        files.append(entry.path)
                        if len(files) > MAX_FILES:
                            raise AdapterError("file-limit-exceeded")
                    else:
                        raise AdapterError("unsupported-file")
        except AdapterError:
            raise
        except OSError:
            raise AdapterError("input-unavailable")

    walk(root_real)
    return sorted(files)


def scan_input(input_dir, on_event=None):
    """Stream normalized-v1 files and return (events_or_None, stats).

    With on_event supplied each valid event is handed to the callback and the
    returned events value is None; otherwise a list of events is returned.
    """
    files = iter_input_files(input_dir)
    stats = {
        "files": len(files),
        "records": 0,
        "valid": 0,
        "discarded": 0,
        "oversized": 0,
        "invalid": 0,
        "ignored": 0,
        "capped": False,
    }
    events = [] if on_event is None else None
    for path in files:
        try:
            if os.path.islink(path):
                raise AdapterError("symlink-refused")
            file_stat = os.lstat(path)
            if stat.S_ISLNK(file_stat.st_mode):
                raise AdapterError("symlink-refused")
            if not stat.S_ISREG(file_stat.st_mode):
                raise AdapterError("unsupported-file")
            handle = open(path, "rb")
        except AdapterError:
            raise
        except OSError:
            raise AdapterError("input-unavailable")
        with handle:
            for raw, oversized in _bounded_lines(handle, MAX_RECORD_BYTES):
                if oversized:
                    stats["records"] += 1
                    stats["discarded"] += 1
                    stats["oversized"] += 1
                    continue
                if not raw.strip():
                    continue
                stats["records"] += 1
                try:
                    event = parse_record_bytes(raw)
                except RecordError:
                    stats["discarded"] += 1
                    stats["invalid"] += 1
                    continue
                if event["status"] in IGNORED_STATUSES:
                    stats["ignored"] += 1
                    continue
                stats["valid"] += 1
                if on_event is not None:
                    on_event(event)
                else:
                    events.append(event)
    return events, stats


def _normalize_catalog_name(value, prefix):
    if not isinstance(value, str) or not value:
        raise AdapterError("invalid-catalogue")
    name = value
    if prefix and name.startswith(prefix):
        name = name[len(prefix):]
    if not _NAME_RE.fullmatch(name):
        raise AdapterError("invalid-catalogue")
    return name


def load_catalog(path):
    """Load a local catalogue snapshot; never follows symlinks."""
    if isinstance(path, os.PathLike):
        path = os.fspath(path)
    if not isinstance(path, str) or not path or "\x00" in path:
        raise AdapterError("invalid-catalogue")
    try:
        file_stat = os.lstat(path)
    except OSError:
        raise AdapterError("catalogue-unavailable")
    if stat.S_ISLNK(file_stat.st_mode):
        raise AdapterError("symlink-refused")
    if not stat.S_ISREG(file_stat.st_mode):
        raise AdapterError("catalogue-unavailable")
    if file_stat.st_size > MAX_CATALOG_BYTES:
        raise AdapterError("catalogue-too-large")
    try:
        with open(path, "rb") as handle:
            raw = handle.read(MAX_CATALOG_BYTES + 1)
    except OSError:
        raise AdapterError("catalogue-unavailable")
    if len(raw) > MAX_CATALOG_BYTES:
        raise AdapterError("catalogue-too-large")
    try:
        data = _strict_json_loads(raw.decode("utf-8"))
    except Exception:
        raise AdapterError("invalid-catalogue")
    if not isinstance(data, dict):
        raise AdapterError("invalid-catalogue")
    version = data.get("v", 1)
    if isinstance(version, bool) or not isinstance(version, int) or version != 1:
        raise AdapterError("invalid-catalogue")

    server = data.get("server", "outeredge")
    if not isinstance(server, str) or not _NAME_RE.fullmatch(server):
        raise AdapterError("invalid-catalogue")

    prefix = data.get("prefix", "")
    if not isinstance(prefix, str) or not _PREFIX_RE.fullmatch(prefix):
        raise AdapterError("invalid-catalogue")

    profile = data.get("profile")
    if profile is not None and (not isinstance(profile, str) or not _ID_RE.fullmatch(profile)):
        raise AdapterError("invalid-catalogue")

    complete = data.get("complete", True)
    if not isinstance(complete, bool):
        raise AdapterError("invalid-catalogue")

    access = data.get("access", "confirmed")
    if not isinstance(access, str) or access not in ("confirmed", "partial", "unconfirmed"):
        raise AdapterError("invalid-catalogue")

    connector = data.get("connector")
    if connector is not None and (not isinstance(connector, str) or not _ID_RE.fullmatch(connector)):
        raise AdapterError("invalid-catalogue")

    raw_tools = data.get("tools")
    if not isinstance(raw_tools, list):
        raise AdapterError("invalid-catalogue")
    tools = set()
    for item in raw_tools:
        if isinstance(item, str):
            tools.add(_normalize_catalog_name(item, prefix))
        elif isinstance(item, dict):
            name = item.get("name", item.get("tool"))
            if not isinstance(name, str):
                raise AdapterError("invalid-catalogue")
            tools.add(_normalize_catalog_name(name, prefix))
        else:
            raise AdapterError("invalid-catalogue")

    aliases = {}
    raw_aliases = data.get("aliases", {})
    if not isinstance(raw_aliases, dict):
        raise AdapterError("invalid-catalogue")
    for alias, target in raw_aliases.items():
        alias_name = _normalize_catalog_name(alias, prefix)
        target_name = _normalize_catalog_name(target, prefix)
        if target_name not in tools:
            raise AdapterError("invalid-catalogue")
        if alias_name != target_name:
            aliases[alias_name] = target_name

    families = {}
    raw_families = data.get("families", {})
    if not isinstance(raw_families, dict):
        raise AdapterError("invalid-catalogue")
    for tool_name, family in raw_families.items():
        canonical = _normalize_catalog_name(tool_name, prefix)
        if not isinstance(family, str) or not _FAMILY_RE.fullmatch(family):
            raise AdapterError("invalid-catalogue")
        if canonical in tools:
            families[canonical] = family

    return {
        "v": 1,
        "server": server,
        "prefix": prefix,
        "profile": profile,
        "complete": complete,
        "access": access,
        "connector": connector,
        "tools": sorted(tools),
        "tool_set": tools,
        "aliases": aliases,
        "families": families,
    }


def catalog_lookup(catalog, server, tool):
    """Match only the verified server plus exact name (or a declared alias)."""
    if server != catalog["server"]:
        return None
    if not isinstance(tool, str):
        return None
    name = tool
    prefix = catalog["prefix"]
    if prefix and name.startswith(prefix):
        name = name[len(prefix):]
    if name in catalog["tool_set"]:
        return name
    if name in catalog["aliases"]:
        return catalog["aliases"][name]
    return None


def compare_catalogs(catalog_a, catalog_b):
    """Compare two loaded catalogues by canonical names, without double counting."""
    set_a = set(catalog_a["tools"])
    set_b = set(catalog_b["tools"])
    common = sorted(set_a & set_b)
    only_a = sorted(set_a - set_b)
    only_b = sorted(set_b - set_a)
    return {
        "server_a": catalog_a["server"],
        "server_b": catalog_b["server"],
        "common": common,
        "only_a": only_a,
        "only_b": only_b,
        "counts": {
            "a": len(set_a),
            "b": len(set_b),
            "common": len(common),
            "only_a": len(only_a),
            "only_b": len(only_b),
            "union": len(set_a | set_b),
        },
    }
