#!/usr/bin/env python3
"""Device-local Outeredge workspace helper.

Implements the interface fixed in references/setup.md ("How it is saved").
Paths (root, to) and data travel in one JSON object on stdin; no user path or
user data is accepted on the command line.

Exit codes: 0 ok, 2 invalid input, 3 revision conflict,
4 denied, locked, unreachable or unwritable,
5 corrupt, unreadable, newer or unknown schema (left untouched, read-only).
"""
from __future__ import annotations

import contextlib
import json
import math
import ntpath
import os
import posixpath
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone

SCHEMA_VERSION = 1
POINTER_FILE = "pointer.json"
STATE_FILE = "state.json"
WORKSPACE_FILE = "workspace.json"
LOCK_FILE = ".workspace.lock"
TEMP_PREFIX = ".workspace-tmp-"

# category -> (relative path, storage kind)
CATEGORIES = {
    "preferences": ("preferences.json", "json"),
    "markets": ("profile/markets.json", "json"),
    "presentation": ("profile/presentation.json", "json"),
    "about": ("profile/about-me.md", "text"),
    "interests": ("profile/research-interests.md", "text"),
}

STATE_SETUPS = ("deferred", "dismissed", "partial", "ready")
WRITE_SETUPS = ("partial", "ready")
LOCK_TIMEOUT_SECONDS = 10.0


class HelperError(Exception):
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


# ---------------------------------------------------------------------------
# Root resolution and the custom-root pointer
# ---------------------------------------------------------------------------

def resolve_default_root(platform=None, env=None, home=None):
    """Return the default workspace root for a platform, env mapping and home."""
    if platform is None:
        platform = sys.platform
    if env is None:
        env = os.environ
    if home is None:
        home = os.path.expanduser("~")

    name = str(platform).lower()
    if name == "darwin":
        return posixpath.join(home, "Library", "Application Support", "Outeredge")
    if name.startswith("win"):
        base = env.get("LOCALAPPDATA")
        if not base:
            base = ntpath.join(home, "AppData", "Local")
        return ntpath.join(base, "Outeredge")
    xdg = env.get("XDG_DATA_HOME")
    if xdg and posixpath.isabs(xdg):
        return posixpath.join(xdg, "outeredge")
    return posixpath.join(home, ".local", "share", "outeredge")


def _default_root_path():
    return os.path.abspath(os.path.expanduser(resolve_default_root()))


def _normalize_root_value(value):
    if not isinstance(value, str) or not value.strip():
        raise HelperError(2, "root must be a non-empty string")
    if "\x00" in value:
        raise HelperError(2, "root contains an invalid character")
    return os.path.abspath(os.path.expanduser(value))


def _pointer_path(default_root):
    return _safe_join(default_root, POINTER_FILE)


def _load_pointer(default_root):
    path = _pointer_path(default_root)
    data = _load_json_file(path, POINTER_FILE)
    if data is None:
        return None
    _check_schema_version(data, POINTER_FILE)
    root = data.get("root")
    if not isinstance(root, str) or not root.strip() or "\x00" in root:
        raise HelperError(5, "pointer.json is corrupt: invalid root")
    if not os.path.isabs(root):
        raise HelperError(5, "pointer.json is corrupt: root must be absolute")
    return os.path.abspath(root)


def _resolve_root(payload):
    if "root" in payload:
        return _normalize_root_value(payload["root"])
    default_root = _default_root_path()
    if os.path.isdir(default_root):
        pointer_root = _load_pointer(default_root)
        if pointer_root is not None:
            if _find_symlink_component(pointer_root):
                raise HelperError(4, "workspace root contains a symbolic link")
            if not os.path.isdir(pointer_root):
                raise HelperError(4, "pointed workspace root is not reachable")
            if not os.access(pointer_root, os.R_OK | os.X_OK):
                raise HelperError(4, "pointed workspace root is not reachable")
            return pointer_root
    return default_root


# ---------------------------------------------------------------------------
# Path and permission safety
# ---------------------------------------------------------------------------

def _find_symlink_component(path):
    """Return the first symbolic-link component in an absolute path, if any."""
    current = os.path.abspath(path)
    seen = set()
    while current and current not in seen:
        seen.add(current)
        if os.path.islink(current):
            return current
        parent = os.path.dirname(current)
        if parent == current:
            break
        current = parent
    return None


def _check_root_path(root):
    if _find_symlink_component(root):
        raise HelperError(4, "workspace root contains a symbolic link")
    if os.path.exists(root) and not os.path.isdir(root):
        raise HelperError(4, "workspace root is not a directory")


def _check_creatable_root(root):
    """Reject a root whose nearest existing ancestor is not a directory."""
    candidate = root
    while not os.path.exists(candidate):
        parent = os.path.dirname(candidate)
        if parent == candidate:
            break
        candidate = parent
    if os.path.exists(candidate) and not os.path.isdir(candidate):
        raise HelperError(4, "workspace root is not reachable")
    if os.path.islink(candidate) and candidate != root:
        raise HelperError(4, "workspace root path contains a symbolic link")


def _safe_relpath(rel):
    return (
        isinstance(rel, str)
        and rel != ""
        and not os.path.isabs(rel)
        and not rel.startswith("/")
        and ".." not in rel.replace("\\", "/").split("/")
        and "\\" not in rel
        and "\x00" not in rel
    )


def _safe_join(root, rel):
    """Join a fixed relative path below root, refusing symlinks and traversal."""
    if not _safe_relpath(rel):
        raise HelperError(4, "unsafe workspace path")
    root_abs = os.path.abspath(root)
    current = root_abs
    if _find_symlink_component(current):
        raise HelperError(4, "workspace root contains a symbolic link")
    for part in rel.split("/"):
        if part in ("", ".", ".."):
            raise HelperError(4, "unsafe workspace path")
        current = os.path.join(current, part)
        if os.path.islink(current):
            raise HelperError(4, "symbolic link in workspace path")
    if os.path.commonpath([root_abs, os.path.abspath(current)]) != root_abs:
        raise HelperError(4, "workspace path escapes the root")
    return current


def _can_write(root):
    if os.path.islink(root):
        return False
    if os.path.exists(root):
        if not os.path.isdir(root):
            return False
        return os.access(root, os.W_OK | os.X_OK)
    candidate = root
    while not os.path.exists(candidate):
        parent = os.path.dirname(candidate)
        if parent == candidate:
            return False
        candidate = parent
    if not os.path.isdir(candidate):
        return False
    return os.access(candidate, os.W_OK | os.X_OK)


def _check_root_access(root, read=False, write=False):
    if not os.path.exists(root):
        return
    bits = 0
    if read:
        bits |= os.R_OK | os.X_OK
    if write:
        bits |= os.W_OK | os.X_OK
    if bits and not os.access(root, bits):
        raise HelperError(4, "workspace root is not accessible")


def _ensure_dir(path):
    if os.path.islink(path):
        raise HelperError(4, "symbolic link in workspace directory")
    if os.path.exists(path):
        if not os.path.isdir(path):
            raise HelperError(4, "workspace path is not a directory")
        # Never chmod an existing directory the helper did not create.
        return
    parent = os.path.dirname(path)
    if parent and parent != path and not os.path.exists(parent):
        _ensure_dir(parent)
    created = False
    try:
        os.mkdir(path, 0o700)
        created = True
    except FileExistsError:
        if os.path.islink(path) or not os.path.isdir(path):
            raise HelperError(4, "workspace directory is not usable")
    except OSError:
        raise HelperError(4, "workspace directory is not writable")
    if created and os.name != "nt":
        try:
            os.chmod(path, 0o700)  # nosemgrep: python.lang.security.audit.insecure-file-permissions.insecure-file-permissions (owner-only directory)
        except OSError:
            raise HelperError(4, "workspace directory permissions cannot be set")


def _ensure_root(root):
    _check_root_path(root)
    _check_creatable_root(root)
    _ensure_dir(root)


def _prepare_writable_root(root):
    _check_root_path(root)
    _check_creatable_root(root)
    if not _can_write(root):
        raise HelperError(4, "workspace root is not writable")
    _ensure_root(root)
    _check_root_path(root)
    _check_root_access(root, read=True, write=True)


def _ensure_parent_dirs(root, rel):
    parent = os.path.dirname(rel)
    if not parent:
        _ensure_root(root)
        return
    current = root
    _ensure_root(current)
    for part in parent.split("/"):
        current = os.path.join(current, part)
        _ensure_dir(current)
    # Verify no symlink appeared in the chain.
    _safe_join(root, rel)


# ---------------------------------------------------------------------------
# Locking
# ---------------------------------------------------------------------------

def _lock_path(root):
    return _safe_join(root, LOCK_FILE)


def _acquire_lock(root):
    path = _lock_path(root)
    flags = os.O_RDWR
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    created = False
    try:
        fd = os.open(path, flags | os.O_CREAT | os.O_EXCL, 0o600)
        created = True
    except FileExistsError:
        try:
            fd = os.open(path, flags)
        except OSError:
            raise HelperError(4, "workspace lock is not available")
    except OSError:
        raise HelperError(4, "workspace lock is not available")
    if created and os.name != "nt":
        try:
            os.fchmod(fd, 0o600)
        except OSError:
            try:
                os.close(fd)
            except OSError:
                pass
            raise HelperError(4, "workspace lock permissions cannot be set")

    deadline = time.monotonic() + LOCK_TIMEOUT_SECONDS
    try:
        try:
            import fcntl
        except ImportError:
            fcntl = None
        if fcntl is not None:
            while True:
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    if time.monotonic() >= deadline:
                        raise HelperError(4, "workspace is locked")
                    time.sleep(0.01)
                except OSError:
                    raise HelperError(4, "workspace lock failed")
        else:
            try:
                import msvcrt
                msvcrt.locking(fd, msvcrt.LK_LOCK, 1)
            except Exception:
                raise HelperError(4, "workspace lock failed")
    except Exception:
        try:
            os.close(fd)
        except OSError:
            pass
        raise
    return fd


def _release_lock(fd):
    try:
        try:
            import fcntl
        except ImportError:
            fcntl = None
        if fcntl is not None:
            try:
                fcntl.flock(fd, fcntl.LOCK_UN)
            except OSError:
                pass
        else:
            try:
                import msvcrt
                try:
                    msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
                except Exception:
                    pass
            except ImportError:
                pass
    finally:
        try:
            os.close(fd)
        except OSError:
            pass


def _sweep_stale_temps(root):
    directories = [root]
    profile = os.path.join(root, "profile")
    try:
        if not os.path.islink(profile) and os.path.isdir(profile):
            directories.append(profile)
    except OSError:
        pass
    for current in directories:
        try:
            with os.scandir(current) as entries:
                items = list(entries)
        except OSError:
            continue
        for entry in items:
            try:
                if entry.is_symlink():
                    continue
                if entry.is_file(follow_symlinks=False) and entry.name.startswith(TEMP_PREFIX):
                    try:
                        os.unlink(entry.path)
                    except OSError:
                        pass
            except OSError:
                continue


@contextlib.contextmanager
def _workspace_lock(root):
    fd = _acquire_lock(root)
    try:
        _sweep_stale_temps(root)
        yield
    finally:
        _release_lock(fd)


# ---------------------------------------------------------------------------
# File IO
# ---------------------------------------------------------------------------

def _read_bytes(path, name):
    if os.path.islink(path):
        raise HelperError(4, "symbolic link refused for %s" % name)
    flags = os.O_RDONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        fd = os.open(path, flags)
    except FileNotFoundError:
        return None
    except PermissionError:
        raise HelperError(4, "permission denied reading %s" % name)
    except OSError:
        raise HelperError(
            5, "%s is corrupt or unreadable; restore or move it before retrying" % name
        )
    try:
        chunks = []
        while True:
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            chunks.append(chunk)
        return b"".join(chunks)
    except PermissionError:
        raise HelperError(4, "permission denied reading %s" % name)
    except OSError:
        raise HelperError(
            5, "%s is corrupt or unreadable; restore or move it before retrying" % name
        )
    finally:
        try:
            os.close(fd)
        except OSError:
            pass


def _decode_utf8(raw, name):
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        raise HelperError(
            5, "%s is corrupt or unreadable; restore or move it before retrying" % name
        )


def _reject_json_constant(value):
    raise ValueError("non-finite JSON number")


def _load_json_file(path, name):
    raw = _read_bytes(path, name)
    if raw is None:
        return None
    text = _decode_utf8(raw, name)
    try:
        data = json.loads(text, parse_constant=_reject_json_constant)
    except (ValueError, TypeError, RecursionError):
        raise HelperError(
            5, "%s is corrupt or unreadable; restore or move it before retrying" % name
        )
    if not isinstance(data, dict):
        raise HelperError(
            5, "%s is corrupt or unreadable; restore or move it before retrying" % name
        )
    return data


def _check_schema_version(obj, name):
    if "schema_version" not in obj:
        raise HelperError(5, "%s is corrupt: missing schema_version" % name)
    version = obj["schema_version"]
    if isinstance(version, bool) or not isinstance(version, int):
        raise HelperError(5, "%s is corrupt: invalid schema_version" % name)
    if version != SCHEMA_VERSION:
        raise HelperError(
            5,
            "%s uses schema_version %s; this helper reads version %s only (read-only)"
            % (name, version, SCHEMA_VERSION),
        )


def _extract_revision(obj, name):
    revision = obj.get("revision", 0)
    if isinstance(revision, bool) or not isinstance(revision, int) or revision < 0:
        raise HelperError(5, "%s is corrupt: invalid revision" % name)
    return revision


def _encode_json(data):
    return (
        json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    ).encode("utf-8")


def _atomic_write(path, data, mode=0o600):
    directory = os.path.dirname(path)
    if os.path.islink(path):
        raise HelperError(4, "symbolic link refused for %s" % os.path.basename(path))
    tmp = None
    fd = None
    try:
        fd, tmp = tempfile.mkstemp(prefix=TEMP_PREFIX, dir=directory)
        if os.name != "nt":
            try:
                os.fchmod(fd, mode)
            except OSError:
                raise HelperError(4, "file permissions cannot be set")
        with os.fdopen(fd, "wb") as handle:
            fd = None
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        if os.path.islink(path):
            raise HelperError(4, "symbolic link refused for %s" % os.path.basename(path))
        os.replace(tmp, path)
        tmp = None
        if os.name != "nt":
            try:
                dir_fd = os.open(directory, os.O_RDONLY)
                try:
                    os.fsync(dir_fd)
                finally:
                    os.close(dir_fd)
            except OSError:
                pass
    except HelperError:
        raise
    except OSError:
        raise HelperError(4, "workspace file is not writable")
    finally:
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass
        if tmp is not None:
            try:
                os.unlink(tmp)
            except OSError:
                pass


# ---------------------------------------------------------------------------
# Time
# ---------------------------------------------------------------------------

def _parse_utc(value):
    if not isinstance(value, str):
        raise HelperError(2, "defer --until requires a UTC time string")
    text = value.strip()
    if not text:
        raise HelperError(2, "defer --until requires a UTC time string")
    if text.endswith("Z"):
        candidate = text[:-1] + "+00:00"
    elif text.endswith("+00:00"):
        candidate = text
    else:
        raise HelperError(2, "defer --until must be a UTC time ending in Z")
    try:
        parsed = datetime.fromisoformat(candidate)
    except ValueError:
        raise HelperError(2, "defer --until is not a valid UTC time")
    if parsed.tzinfo is None or parsed.utcoffset() != timedelta(0):
        raise HelperError(2, "defer --until must be a UTC time")
    return parsed.astimezone(timezone.utc)


def _format_utc(moment):
    moment = moment.astimezone(timezone.utc)
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def _now_utc():
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------------------
# State and workspace index
# ---------------------------------------------------------------------------

def _state_path(root):
    return _safe_join(root, STATE_FILE)


def _load_state(root):
    path = _state_path(root)
    data = _load_json_file(path, STATE_FILE)
    if data is None:
        return None
    _check_schema_version(data, STATE_FILE)
    setup = data.get("setup")
    if setup is not None and setup not in STATE_SETUPS:
        raise HelperError(5, "state.json is corrupt: invalid setup value")
    if setup == "deferred":
        until = data.get("defer_until_utc")
        if until is not None:
            if not isinstance(until, str):
                raise HelperError(5, "state.json is corrupt: invalid defer_until_utc")
            try:
                _parse_utc(until)
            except HelperError:
                raise HelperError(5, "state.json is corrupt: invalid defer_until_utc")
    return data


def _build_state(existing, setup, defer_until=None):
    state = dict(existing) if existing else {}
    state.pop("defer_until_utc", None)
    state["schema_version"] = SCHEMA_VERSION
    state["setup"] = setup
    if defer_until is not None:
        state["defer_until_utc"] = defer_until
    ordered = {
        "schema_version": state.pop("schema_version"),
        "setup": state.pop("setup"),
    }
    if defer_until is not None:
        ordered["defer_until_utc"] = state.pop("defer_until_utc")
    ordered.update(state)
    return ordered


def _write_state(root, state):
    _ensure_root(root)
    _atomic_write(_state_path(root), _encode_json(state))


def _workspace_path(root):
    return _safe_join(root, WORKSPACE_FILE)


def _load_workspace(root):
    path = _workspace_path(root)
    data = _load_json_file(path, WORKSPACE_FILE)
    if data is None:
        return None
    _check_schema_version(data, WORKSPACE_FILE)
    categories = data.get("categories", {})
    if categories is None:
        categories = {}
    if not isinstance(categories, dict):
        raise HelperError(5, "workspace.json is corrupt: invalid categories")
    for name, entry in categories.items():
        if not isinstance(entry, dict):
            raise HelperError(5, "workspace.json is corrupt: invalid category entry")
        rel = entry.get("path")
        if not _safe_relpath(rel):
            raise HelperError(5, "workspace.json is corrupt: unsafe category path")
        if name in CATEGORIES and rel != CATEGORIES[name][0]:
            raise HelperError(5, "workspace.json is corrupt: unexpected category path")
        revision = entry.get("revision", 0)
        if (
            isinstance(revision, bool)
            or not isinstance(revision, int)
            or revision < 0
        ):
            raise HelperError(5, "workspace.json is corrupt: invalid revision")
    workspace_id = data.get("workspace_id")
    if workspace_id is not None and not isinstance(workspace_id, str):
        raise HelperError(5, "workspace.json is corrupt: invalid workspace_id")
    return data


def _new_workspace():
    return {"schema_version": SCHEMA_VERSION, "workspace_id": "local-01", "categories": {}}


def _write_workspace(root, workspace):
    _ensure_root(root)
    _atomic_write(_workspace_path(root), _encode_json(workspace))


# ---------------------------------------------------------------------------
# Category operations
# ---------------------------------------------------------------------------

def _validate_category(name):
    if not isinstance(name, str) or name not in CATEGORIES:
        raise HelperError(2, "unknown category: %s" % (name,))
    if os.path.isabs(name) or "/" in name or "\\" in name or ".." in name:
        raise HelperError(2, "invalid category name: %s" % (name,))
    return name


def _category_path(root, name):
    return _safe_join(root, CATEGORIES[name][0])


def _missing_indexed_message(rel, name):
    return "%s is listed in workspace.json but missing; run forget %s to remove it" % (
        rel,
        name,
    )


def _read_category(root, name, workspace):
    """Return the public read value for an indexed category."""
    rel, kind = CATEGORIES[name]
    path = _category_path(root, name)
    if kind == "json":
        data = _load_json_file(path, rel)
        if data is None:
            raise HelperError(5, _missing_indexed_message(rel, name))
        _check_schema_version(data, rel)
        # The inline revision in a JSON category file is authoritative.
        revision = _extract_revision(data, rel)
        result = dict(data)
        result["schema_version"] = SCHEMA_VERSION
        result["revision"] = revision
        return result
    raw = _read_bytes(path, rel)
    if raw is None:
        raise HelperError(5, _missing_indexed_message(rel, name))
    return _decode_utf8(raw, rel)


def _current_revision(root, name, workspace):
    rel, kind = CATEGORIES[name]
    path = _category_path(root, name)
    categories = workspace.get("categories") or {}
    entry = categories.get(name)
    if kind == "json":
        data = _load_json_file(path, rel)
        if data is None:
            if entry is not None:
                raise HelperError(5, _missing_indexed_message(rel, name))
            return 0
        _check_schema_version(data, rel)
        # Inline JSON revision is authoritative; workspace.json mirrors it.
        return _extract_revision(data, rel)
    # Markdown categories have no in-file revision: workspace.json is the only one.
    if entry is not None:
        if not os.path.exists(path) and not os.path.islink(path):
            raise HelperError(5, _missing_indexed_message(rel, name))
        return entry.get("revision", 0)
    if os.path.exists(path) or os.path.islink(path):
        raise HelperError(
            3,
            "revision conflict for %s: existing unindexed file; move the file away to keep it, or run forget %s to delete it"
            % (name, name),
        )
    return 0


def _cmd_status(payload):
    root = _resolve_root(payload)
    _check_root_path(root)
    _check_creatable_root(root)
    if os.path.exists(root):
        if not os.access(root, os.R_OK | os.X_OK):
            raise HelperError(4, "workspace root is not accessible")
        _check_root_access(root, read=True)
        state = _load_state(root)
        workspace = _load_workspace(root)
    else:
        state = None
        workspace = None

    categories = {}
    if workspace is not None:
        for name in sorted(workspace.get("categories", {})):
            if name in CATEGORIES:
                if not os.path.exists(_category_path(root, name)):
                    continue
                entry = workspace["categories"][name]
                value = _read_category(root, name, workspace)
                if isinstance(value, dict):
                    revision = value["revision"]
                else:
                    revision = entry.get("revision", 0)
                categories[name] = {"revision": revision}

    setup = state.get("setup") if state else None
    defer_until = None
    if state and setup == "deferred":
        defer_until = state.get("defer_until_utc")
    return {
        "schema_version": SCHEMA_VERSION,
        "root": root,
        "setup": setup,
        "defer_until_utc": defer_until,
        "writable": _can_write(root),
        "categories": categories,
    }


def _cmd_read(payload, names):
    for name in names:
        _validate_category(name)
    root = _resolve_root(payload)
    _check_root_path(root)
    _check_creatable_root(root)
    if not os.path.exists(root):
        return {"categories": {}}
    _check_root_access(root, read=True)
    workspace = _load_workspace(root)
    if workspace is None:
        return {"categories": {}}
    indexed = workspace.get("categories", {})
    result = {}
    seen = set()
    for name in names:
        if name in seen:
            continue
        seen.add(name)
        if name in indexed:
            result[name] = _read_category(root, name, workspace)
    return {"categories": result}


def _cmd_write(payload, name, expected):
    _validate_category(name)
    if "data" not in payload:
        raise HelperError(2, "write requires data")
    data = payload["data"]
    setup_option = None
    if "setup" in payload:
        setup_option = payload["setup"]
        if not isinstance(setup_option, str) or setup_option not in WRITE_SETUPS:
            raise HelperError(2, "setup must be partial or ready")
    rel, kind = CATEGORIES[name]
    if kind == "json":
        if not isinstance(data, dict):
            raise HelperError(2, "JSON category data must be a JSON object")
        if "schema_version" in data:
            version = data["schema_version"]
            if isinstance(version, bool) or not isinstance(version, int):
                raise HelperError(2, "schema_version must be a positive integer")
            if version != SCHEMA_VERSION:
                raise HelperError(
                    5,
                    "%s schema_version %s is not supported (read-only)" % (rel, version),
                )
        try:
            _check_finite_data(data, rel)
        except RecursionError:
            raise HelperError(2, "stdin nesting is too deep")
    else:
        if not isinstance(data, str):
            raise HelperError(2, "markdown category data must be a text string")
        content = data

    root = _resolve_root(payload)
    _prepare_writable_root(root)
    with _workspace_lock(root):
        _check_root_path(root)
        _check_root_access(root, read=True, write=True)
        if not _can_write(root):
            raise HelperError(4, "workspace root is not writable")
        workspace = _load_workspace(root) if os.path.exists(root) else None
        if workspace is None:
            workspace = _new_workspace()
        existing_state = None
        if setup_option is not None and os.path.exists(root):
            existing_state = _load_state(root)
        current = _current_revision(root, name, workspace)
        if current != expected:
            raise HelperError(
                3,
                "revision conflict for %s: expected %s, current %s"
                % (name, expected, current),
            )
        new_revision = current + 1
        if kind == "json":
            out = {"schema_version": SCHEMA_VERSION, "revision": new_revision}
            for key, value in data.items():
                if key not in ("schema_version", "revision"):
                    out[key] = value
            try:
                body = _encode_json(out)
            except (ValueError, TypeError):
                raise HelperError(
                    2, "%s data must contain only finite JSON numbers" % rel
                )
        else:
            try:
                body = content.encode("utf-8")
            except UnicodeEncodeError:
                raise HelperError(2, "markdown category data must be valid Unicode")

        _ensure_parent_dirs(root, rel)
        target = _category_path(root, name)
        _atomic_write(target, body, mode=0o600)

        # Update the index only after the category file has landed.
        categories = workspace.get("categories")
        if categories is None:
            categories = {}
            workspace["categories"] = categories
        old_entry = categories.get(name)
        new_entry = dict(old_entry) if isinstance(old_entry, dict) else {}
        new_entry["path"] = rel
        new_entry["revision"] = new_revision
        categories[name] = new_entry
        if workspace.get("schema_version") != SCHEMA_VERSION:
            workspace["schema_version"] = SCHEMA_VERSION
        if "workspace_id" not in workspace:
            workspace["workspace_id"] = "local-01"
        _write_workspace(root, workspace)

        if setup_option is not None:
            state_payload = _build_state(existing_state, setup_option)
            _write_state(root, state_payload)
    return {
        "ok": True,
        "category": name,
        "revision": new_revision,
        "setup": setup_option,
    }


def _cmd_defer(payload, days, until):
    root = _resolve_root(payload)
    if until is not None:
        moment = _parse_utc(until)
    else:
        try:
            moment = _now_utc() + timedelta(days=days)
        except (OverflowError, ValueError):
            raise HelperError(2, "defer --days is out of range")
    until_text = _format_utc(moment)
    _prepare_writable_root(root)
    with _workspace_lock(root):
        _check_root_path(root)
        _check_root_access(root, read=True, write=True)
        if not _can_write(root):
            raise HelperError(4, "workspace root is not writable")
        existing = _load_state(root) if os.path.exists(root) else None
        state = _build_state(existing, "deferred", until_text)
        _write_state(root, state)
    return {"ok": True, "setup": "deferred", "defer_until_utc": until_text}


def _cmd_dismiss(payload):
    root = _resolve_root(payload)
    _prepare_writable_root(root)
    with _workspace_lock(root):
        _check_root_path(root)
        _check_root_access(root, read=True, write=True)
        if not _can_write(root):
            raise HelperError(4, "workspace root is not writable")
        existing = _load_state(root) if os.path.exists(root) else None
        state = _build_state(existing, "dismissed")
        _write_state(root, state)
    return {"ok": True, "setup": "dismissed"}


def _normalize_set_root_value(value):
    if not isinstance(value, str) or not value.strip():
        raise HelperError(2, "root must be a non-empty string")
    if "\x00" in value:
        raise HelperError(2, "root contains an invalid character")
    if not os.path.isabs(value):
        raise HelperError(2, "set-root root must be an absolute path")
    return os.path.abspath(value)


def _validate_set_root_target(root):
    _check_root_path(root)
    parent = os.path.dirname(root)
    if not parent or not os.path.isdir(parent):
        raise HelperError(4, "set-root parent directory does not exist")


def _create_set_root_leaf(root):
    _validate_set_root_target(root)
    if os.path.exists(root):
        if not os.path.isdir(root):
            raise HelperError(4, "set-root target is not a directory")
        return False
    try:
        os.mkdir(root, 0o700)
    except FileExistsError:
        if os.path.islink(root) or not os.path.isdir(root):
            raise HelperError(4, "set-root target is not usable")
        return False
    except OSError:
        raise HelperError(4, "set-root target cannot be created")
    if os.name != "nt":
        try:
            os.chmod(root, 0o700)  # nosemgrep: python.lang.security.audit.insecure-file-permissions.insecure-file-permissions (owner-only directory)
        except OSError:
            try:
                os.rmdir(root)
            except OSError:
                pass
            raise HelperError(4, "set-root target permissions cannot be set")
    return True


def _inspect_pointer_for_repair(default_root):
    path = _pointer_path(default_root)
    raw = _read_bytes(path, POINTER_FILE)
    if raw is None:
        return None
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return "corrupt"
    try:
        data = json.loads(text, parse_constant=_reject_json_constant)
    except (ValueError, TypeError, RecursionError):
        return "corrupt"
    if not isinstance(data, dict):
        return "corrupt"
    version = data.get("schema_version")
    if isinstance(version, bool) or not isinstance(version, int):
        return "corrupt"
    if version != SCHEMA_VERSION:
        raise HelperError(
            5,
            "pointer.json uses schema_version %s; this helper reads version %s only (read-only)"
            % (version, SCHEMA_VERSION),
        )
    return data


def _cmd_set_root(payload):
    if "root" not in payload:
        raise HelperError(2, "set-root requires root")
    root = _normalize_set_root_value(payload["root"])
    _validate_set_root_target(root)
    default_root = _default_root_path()
    _prepare_writable_root(default_root)
    with _workspace_lock(default_root):
        _check_root_path(default_root)
        _check_root_access(default_root, read=True, write=True)
        if not _can_write(default_root):
            raise HelperError(4, "default workspace location is not writable")
        _inspect_pointer_for_repair(default_root)
        created = _create_set_root_leaf(root)
        try:
            _atomic_write(
                _pointer_path(default_root),
                _encode_json({"schema_version": SCHEMA_VERSION, "root": root}),
            )
        except Exception:
            if created:
                try:
                    os.rmdir(root)
                except OSError:
                    pass
            raise
    return {"ok": True, "root": root}


def _cmd_export(payload, names):
    for name in names:
        _validate_category(name)
    if "to" not in payload:
        raise HelperError(2, "export requires to")
    to_value = payload["to"]
    if not isinstance(to_value, str) or not to_value.strip():
        raise HelperError(2, "to must be a non-empty string")
    if "\x00" in to_value:
        raise HelperError(2, "to contains an invalid character")
    root = _resolve_root(payload)
    target = os.path.abspath(os.path.expanduser(to_value))
    _check_root_path(root)
    _check_creatable_root(root)
    if os.path.islink(target) or _find_symlink_component(target):
        raise HelperError(4, "export target contains a symbolic link")
    if os.path.exists(target):
        raise HelperError(2, "export target already exists")
    parent = os.path.dirname(target)
    if not parent or not os.path.isdir(parent):
        raise HelperError(4, "export directory does not exist")
    if not os.access(parent, os.W_OK | os.X_OK):
        raise HelperError(4, "export directory is not writable")

    if os.path.exists(root):
        _check_root_access(root, read=True)
    workspace = _load_workspace(root) if os.path.exists(root) else None
    indexed = (workspace or {}).get("categories", {})
    categories = {}
    seen = set()
    for name in names:
        if name in seen:
            continue
        seen.add(name)
        if name not in indexed:
            raise HelperError(2, "category is not set: %s" % name)
        categories[name] = _read_category(root, name, workspace)
    bundle = {
        "schema_version": SCHEMA_VERSION,
        "exported_at_utc": _format_utc(_now_utc()),
        "categories": categories,
    }
    body = _encode_json(bundle)

    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        fd = os.open(target, flags, 0o600)
    except FileExistsError:
        raise HelperError(2, "export target already exists")
    except OSError:
        raise HelperError(4, "export target is not writable")
    try:
        if os.name != "nt":
            try:
                os.fchmod(fd, 0o600)
            except OSError:
                pass
        with os.fdopen(fd, "wb") as handle:
            fd = None
            handle.write(body)
            handle.flush()
            os.fsync(handle.fileno())
    except OSError:
        try:
            if fd is not None:
                os.close(fd)
        except OSError:
            pass
        try:
            os.unlink(target)
        except OSError:
            pass
        raise HelperError(4, "export file could not be written")
    return {"ok": True, "to": target, "categories": sorted(categories)}


def _cmd_forget(payload, names):
    for name in names:
        _validate_category(name)
    root = _resolve_root(payload)
    _check_root_path(root)
    if not os.path.exists(root):
        return {"ok": True, "forgotten": []}
    if not _can_write(root):
        raise HelperError(4, "workspace root is not writable")
    _check_root_access(root, read=True, write=True)
    with _workspace_lock(root):
        _check_root_path(root)
        _check_root_access(root, read=True, write=True)
        workspace = _load_workspace(root)
        indexed = (workspace or {}).get("categories") or {}
        forgotten = []
        indexed_forgotten = []
        files_to_remove = []
        seen_names = set()
        for name in names:
            if name in seen_names:
                continue
            seen_names.add(name)
            rel, kind = CATEGORIES[name]
            path = _category_path(root, name)
            if os.path.islink(path):
                raise HelperError(4, "symbolic link refused for %s" % rel)
            is_indexed = name in indexed
            if is_indexed and not os.path.exists(path):
                # An indexed but missing file is already forgotten; finish the index repair.
                indexed_forgotten.append(name)
                forgotten.append(name)
                continue
            if not is_indexed and not os.path.exists(path):
                continue
            if not os.path.isfile(path):
                raise HelperError(4, "%s is not a regular file" % rel)
            try:
                if kind == "json":
                    data = _load_json_file(path, rel)
                    if data is None:
                        if is_indexed:
                            indexed_forgotten.append(name)
                            forgotten.append(name)
                        continue
                    _check_schema_version(data, rel)
                    _extract_revision(data, rel)
                else:
                    raw = _read_bytes(path, rel)
                    if raw is None:
                        if is_indexed:
                            indexed_forgotten.append(name)
                            forgotten.append(name)
                        continue
                    _decode_utf8(raw, rel)
            except HelperError as exc:
                if exc.code == 5:
                    raise HelperError(
                        5, "%s; inspect the file at %s" % (exc.message, path)
                    )
                raise
            files_to_remove.append(path)
            forgotten.append(name)
            if is_indexed:
                indexed_forgotten.append(name)

        # Remove data files first, then update the index.
        for path in files_to_remove:
            try:
                os.unlink(path)
            except FileNotFoundError:
                continue
            except OSError:
                raise HelperError(4, "workspace file could not be deleted")
        if indexed_forgotten:
            categories = workspace.get("categories", {})
            for name in indexed_forgotten:
                categories.pop(name, None)
            if workspace.get("schema_version") != SCHEMA_VERSION:
                workspace["schema_version"] = SCHEMA_VERSION
            _write_workspace(root, workspace)
    return {"ok": True, "forgotten": forgotten}


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _split_args(tokens, value_options):
    positional = []
    options = {}
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if token.startswith("--"):
            if "=" in token:
                name, value = token.split("=", 1)
                index += 1
            else:
                name = token
                if index + 1 >= len(tokens):
                    raise HelperError(2, "missing value for %s" % name)
                value = tokens[index + 1]
                index += 2
            if name not in value_options:
                raise HelperError(2, "unknown option: %s" % name)
            if name in options:
                raise HelperError(2, "duplicate option: %s" % name)
            options[name] = value
        elif token.startswith("-") and token != "-":
            raise HelperError(2, "unknown option: %s" % token)
        else:
            positional.append(token)
            index += 1
    return positional, options


def _parse_nonneg_int(text, label):
    if not isinstance(text, str) or not text.isascii() or not text.isdigit():
        raise HelperError(2, "%s must be a non-negative integer" % label)
    try:
        return int(text)
    except (ValueError, OverflowError):
        raise HelperError(2, "%s must be a non-negative integer" % label)


def _check_finite_data(value, rel):
    if isinstance(value, float) and not math.isfinite(value):
        raise HelperError(2, "%s data must contain only finite JSON numbers" % rel)
    if isinstance(value, dict):
        for item in value.values():
            _check_finite_data(item, rel)
    elif isinstance(value, list):
        for item in value:
            _check_finite_data(item, rel)


def _parse_stdin(stdin_text):
    if stdin_text is None:
        stdin_text = ""
    if not stdin_text.strip():
        return {}
    try:
        payload = json.loads(stdin_text, parse_constant=_reject_json_constant)
    except (ValueError, TypeError, RecursionError):
        raise HelperError(2, "stdin must be one JSON object")
    if not isinstance(payload, dict):
        raise HelperError(2, "stdin must be one JSON object")
    return payload


def execute(argv, stdin_text=None):
    """Run one helper invocation; return (exit_code, payload_object)."""
    try:
        if not argv:
            raise HelperError(2, "missing command")
        command = argv[0]
        rest = argv[1:]
        payload = _parse_stdin(stdin_text)

        if command == "status":
            positional, options = _split_args(rest, set())
            if positional or options:
                raise HelperError(2, "status accepts no arguments")
            return 0, _cmd_status(payload)

        if command == "read":
            positional, options = _split_args(rest, set())
            if not positional:
                raise HelperError(2, "read requires at least one category")
            if options:
                raise HelperError(2, "read accepts no options")
            return 0, _cmd_read(payload, positional)

        if command == "write":
            positional, options = _split_args(rest, {"--expect-revision"})
            if len(positional) != 1:
                raise HelperError(2, "write requires exactly one category")
            if "--expect-revision" not in options:
                raise HelperError(2, "write requires --expect-revision N")
            expected = _parse_nonneg_int(options["--expect-revision"], "--expect-revision")
            return 0, _cmd_write(payload, positional[0], expected)

        if command == "defer":
            positional, options = _split_args(rest, {"--days", "--until"})
            if positional:
                raise HelperError(2, "defer accepts no positional arguments")
            if ("--days" in options) == ("--until" in options):
                raise HelperError(2, "defer requires exactly one of --days or --until")
            if "--days" in options:
                days = _parse_nonneg_int(options["--days"], "--days")
                return 0, _cmd_defer(payload, days, None)
            return 0, _cmd_defer(payload, None, options["--until"])

        if command == "dismiss":
            positional, options = _split_args(rest, set())
            if positional or options:
                raise HelperError(2, "dismiss accepts no arguments")
            return 0, _cmd_dismiss(payload)

        if command == "set-root":
            positional, options = _split_args(rest, set())
            if positional or options:
                raise HelperError(2, "set-root accepts no arguments")
            return 0, _cmd_set_root(payload)

        if command == "export":
            positional, options = _split_args(rest, set())
            if not positional:
                raise HelperError(2, "export requires at least one category")
            if options:
                raise HelperError(2, "export accepts no options; pass to on stdin")
            return 0, _cmd_export(payload, positional)

        if command == "forget":
            positional, options = _split_args(rest, set())
            if not positional:
                raise HelperError(2, "forget requires at least one category")
            if options:
                raise HelperError(2, "forget accepts no options")
            return 0, _cmd_forget(payload, positional)

        raise HelperError(2, "unknown command: %s" % command)
    except HelperError as exc:
        return exc.code, {"error": {"code": exc.code, "message": exc.message}}
    except Exception:
        return 4, {"error": {"code": 4, "message": "operation failed"}}


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    if sys.stdin.isatty():
        stdin_text = ""
    else:
        try:
            stdin_text = sys.stdin.read()
        except OSError:
            stdin_text = ""
    code, payload = execute(argv, stdin_text)
    sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
    if code != 0:
        message = ""
        error = payload.get("error")
        if isinstance(error, dict):
            message = str(error.get("message", ""))
        if message:
            sys.stderr.write("error: %s\n" % message)
    return code


if __name__ == "__main__":
    sys.exit(main())
