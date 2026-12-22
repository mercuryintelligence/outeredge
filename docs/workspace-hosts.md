# Outeredge Workspace: host matrix

What the Workspace features (plugin 1.1.0) need from each host, and how far each cell is proven.
**Verified** means a named client and version were exercised on the date shown, with evidence on PROGRAM-72.
**Documented** means the host's own documentation describes the capability, but we did not exercise it.
**Not tested** means neither. Never present a documented or untested cell as working.

| Capability | Claude Code 2.1.354 (Linux) | Codex CLI 0.177.4 (Linux) | Claude desktop and web, Codex app | Other MCP clients |
|---|---|---|---|---|
| Plugin install from the marketplace | Verified 2026-12-22: clean install at 1.1.0, update 1.0.1 → 1.1.0 | Verified 2026-12-22: clean install at 1.1.0 | Documented | Not tested; use the ZIP |
| Skill ZIP install | Verified 2026-12-22: every reference resolves, generation is reproducible | Same ZIP | Documented | Documented |
| OAuth sign-in (default path) | Documented (PROGRAM-55 block in the plugin) | Documented | Documented | Documented; a scoped API key is fallback only |
| First turn: answer first, setup offer only when no request | Verified 2026-12-21 with claude -p, the plugin and Sonnet (PROGRAM-72 journal seq 3; client version as installed that day) | Verified 2026-12-21 with codex exec 0.177.4; MCP calls cannot be approved in exec mode, so the skill must not substitute other sources | Not tested | Not tested |
| Local files (device workspace helper) | Verified 2026-12-22 on Linux: write, read, profile kept across a reinstall | Same helper, not run inside Codex | Not available in a remote sandbox: session-only preferences | Depends on the host |
| Python 3 for the helpers and recipes | Verified (Python 3.14 on Linux) | Same interpreter | Not available on web: native processing instead | Depends on the host |
| Windows and PowerShell | Not tested. PowerShell has no heredoc: pipe the JSON with `@'...'@ \| python workspace.py ...`. chmod is a no-op and junctions are not detected (see references/workspace.md) | Not tested | Not applicable | Not tested |
| macOS | Not tested | Not tested | Not applicable | Not tested |
| Subagents or delegation | Documented | Documented | Not available | Depends on the host |
| Charts and artifacts | Documented | Not available in the CLI: inline table or text chart | Documented (artifacts) | Text fallback |
| Goals and repeated checks | Documented (`/loop`); the skill offers a prompt and waits for activation | Not tested | Not available: one pass per turn | Not available |
| Schedulers and notifications | Not tested; the skill never claims background monitoring without a running mechanism | Not tested | Not available | Not available |

Evidence: the P01 run of 2026-12-22 and the first-turn trials of 2026-12-21 are journalled on PROGRAM-72. Update a cell only with the client, its version, the date and the evidence.
