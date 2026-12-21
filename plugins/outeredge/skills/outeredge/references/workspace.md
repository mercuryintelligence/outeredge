# Personal and project workspace

The device profile described in [setup](setup.md) lives in one authorised workspace. This reference covers where a project workspace may live, how content and permissions take precedence, and the integrity rules the helper enforces. The helper command table, stdin shapes and state locations are defined in [setup](setup.md).

## Device and project modes

- **Device mode** uses the operating-system default root (macOS Application Support, Linux XDG data directory or `~/.local/share/outeredge`, Windows LocalAppData). Resolve it with the helper and show the resolved path before the first write. A confirmed custom root is stored with `set-root`: the default location then holds only `pointer.json` (`{"schema_version": 1, "root": "<absolute path>"}`). An explicit `root` on stdin overrides the pointer for that one command; when absent, commands follow the pointer, then the default. If the pointed root is unreachable, commands exit `4` and never fall back to a second profile.
- **Project mode** uses one of two explicitly chosen locations:
  - a personal folder under the device workspace at `projects/<local-id>/`; or
  - `<repo>/.outeredge/`, only when the user explicitly selects that directory.

Never find a workspace by walking up parent directories. A project folder is not loaded automatically; the user chooses it for the session.

## Version control and untrusted repositories

Keep project workspace data out of version control. Do not edit `.gitignore`, Git configuration or hooks to hide it. Before writing into `<repo>/.outeredge/`, tell the user to keep that directory untracked or excluded by their own configuration, and verify that no workspace file is already tracked or staged. If the repository cannot be trusted, do not use its workspace: a project can never choose a new home, run scripts, read history or widen permissions.

Detect and warn when a chosen root is inside a third-party sync folder (iCloud Drive, Dropbox, OneDrive and similar). Outeredge does not sync the workspace itself and cannot promise who can read a synced folder.

## Precedence

- **Content:** current request, then session, then an authorised project, then the device profile, then defaults. A one-off correction applies to the current request only and is not written to disk.
- **Permissions:** apply the strictest of user, host and device limits. A project may narrow a watchlist or a budget; it cannot enable delegation, network access, scripts, a new root or history reads by itself.
- Unknown fields in saved JSON are preserved but inert. No saved field can enable code, supply credentials or widen permissions.

## Integrity

The helper is the only writer of a workspace. It enforces:

- a temporary file in the same directory, fsync and atomic `os.replace` for every saved file;
- a per-workspace lock so concurrent writers cannot lose an update, and a revision check (`--expect-revision N`) so a stale writer receives the revision-conflict exit code;
- the index (`workspace.json`) records the path and current revision of every category as `categories.<name> = {"path", "revision"}` and is updated only after category files are written; the inline revision in a JSON category file is authoritative and `workspace.json` mirrors it, while for Markdown categories `workspace.json` is the only revision and they are read and written as one text value;
- private permissions on POSIX: directories `0700`, files `0600`; folders are created only when needed;
- refusal of symbolic links in the workspace root or target paths, absolute or `..` category names, and an export target that is a link; an existing export target is refused with exit `2` and never overwritten;
- permission-denied reads or writes exit `4`; corrupt, unreadable-format or newer/unknown-schema files are left untouched, read-only and exit `5`;
- selective export writes one new JSON file `{"schema_version": 1, "exported_at_utc": "...", "categories": {...}}` and deletion touches only the named categories; nothing outside the chosen root and export target is read or written.

The user's Markdown files remain readable and editable. Keep human notes separate from generated sections with explicit delimiters; if delimiters are missing or conflict, save a side-by-side proposal instead of rewriting the user's notes. Never delete user content during updates or cache removal. Never store credentials, holdings, positions, orders or other sensitive data.
