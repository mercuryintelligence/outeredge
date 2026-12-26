# Changelog

All notable changes to this project are documented here.

## [1.1.2] — 2026-12-26 — z-score and ADR examples, corrections (PROGRAM-215)

- Two new Python examples that run on your computer, on data already read through the connector. `zscore`: how far the latest daily close of any future or spread lies from its average, in standard deviations. It gives no value when a trade date is missing or a holiday date does not fit the market. `move-adr`: a move over 1, 5 or 20 trade dates divided by the average daily range.
- `SKILL.md` lists the bundled scripts and tells the agent to check them, and to run the one that fits, before it writes its own calculation.
- Correct what 1.1.1 said about SR3 and ZQ contracts in `query_candles`: they have no stored bars for now. While the market is open, only the bar that is still forming is served; while it is closed, the read is refused.
- Setup no longer reads missing bars as an expired contract. It looks at the contracts that are listed or active.
- A question about a named contract, such as "what is `ZNH27` doing?", starts with the right symbol for each tool.
- Describe the three studies of the SR3 curve in `query_studies`: PCA, Nelson-Siegel fit and convexity.
- Say that a `scope_id` in `query_options` carries a one-digit year, and that a missing `stir_matrix` spread is named as missing.
- README and docs start with the connection, the setup and a short tour. The examples use contracts such as `ZNH27`.
- Codex guide: the way with only the CLI also ends with a `/mcp` check.
- Client table: ChatGPT (private app), claude.ai, Claude Code, the Codex app, Codex CLI and VS Code with Copilot are now shown as verified. Their sign-in tests were on record.
- The release text starts with how to update.
- Connection guide: the volatility regime counts exchange trade dates since 2026-12-21, no longer UTC days.
- CI finds more forms of the old claim that contracts are not served.

## [1.1.1] — 2026-12-24 — Explicit futures contracts (PROGRAM-139)

- Correct the skill and the docs: explicit contracts such as `ESH27` and `SR3H27` are served, with raw traded prices. 1.1.0 said that only the front continuous series was served, and the setup refused contracts.
- Always prefer the explicit contract, for current prices and for its history. When you name only a market, the skill reads the active contract. `c1` stays for a long history across rolls, mainly in scripts, and for the tools that take no other form: for now its bars have no bid or ask volume, VWAP, POC, VAH or VAL. A table lists which tool takes which form.
- State the present limit of SR3 and ZQ contracts in `query_candles`: bars of the current trade date only.
- Setup saves explicit contracts, offers the listed SR3 contracts to users who follow short-term rates, and says when a saved contract has expired instead of rolling it silently.
- CI fails if the old claim returns.

## [1.1.0] — 2026-12-23 — Outeredge Workspace (PROGRAM-72)

- Answer the request first. Offer setup only after a useful result and only when the session can reach the user's own device. End each reply with at most one request.
- Optional device-local workspace: preferences, markets, presentation and notes saved by a bundled stdlib helper with revisions, a per-workspace lock and owner-only permissions. Nothing is stored on the server.
- Research method levels (focused, connected, exploratory) with an alternative explanation and a distinguishing check for material interpretations.
- Session follow-up templates and a pure monitor evaluator; offline recipes for ES/ZN correlation and SOFR-IORB spreads; an offline usage audit.
- Bounded client reads (one queue per question, flat news arguments, the time left to the original deadline) and selective research delegation to the client's own subagents only when the user and host permit it (PROGRAM-75, #155).
- A portable plugin ZIP (`skills/outeredge-plugin.zip`: `plugin.json`, `mcp.json` and `skills/`) for ChatGPT, built reproducibly with the skill ZIP and checked in CI.
- Client guides: Claude installs the plugin from the marketplace repository; ChatGPT installs the plugin ZIP; Antigravity CLI replaces Gemini CLI; Grok web uses Connect apps. The plugin is the preferred route and a bare connector is the fallback.
- Right after a scheduled release, check squawks for the figure while the calendar has no actual yet. Quote it as provisional with its time and confirm it against the calendar.

## [1.0.1] — not released on its own, part of 1.1.0

- Read independent market and research queries in parallel within the client's limits. Refine only the branches that need more evidence.
- Compare SOFR and IORB from separate sources on aligned observation dates. Use economic state snapshots only on profiles that serve them.

## [1.0.0] — not released, starting point of this plugin

PROGRAM-69 reset the earlier 3.0.x drafts to this version. The first GitHub Release with these changes is 1.1.0. The older tag `v1.0.0` is a different plugin line.

- Introduce the `outeredge` marketplace, plugin, MCP server, and shared workflow skill for Claude Code and Codex.
- OAuth sign-in is the default in every client (PROGRAM-55). The Claude Code plugin carries its OAuth block (registered client, local callback 8766, scopes `openid offline_access`), so it signs in without an API key or `OUTEREDGE_MCP_TOKEN`.
- The connection guide, README, troubleshooting and MCP examples lead with OAuth sign-in for Claude, Claude Code, Codex, Hermes and other clients. A scoped API key is documented only as a fallback for clients that cannot sign in with OAuth.
- One source for every harness (PROGRAM-56): `plugins/outeredge/plugin.json` feeds every manifest and the install table, generated by `scripts/build-packages.py` and checked in CI, with a generic route through `npx skills add` for other agents.
- CI requires the Claude plugin's OAuth block, forbids auth headers in both packaged configs, and requires a higher plugin version whenever `plugins/outeredge/` changes.
- Package the workflow skill as a reproducible ZIP for the operator-cut GitHub Release.

Earlier history, including the older release tagged `v2.0.0`, is in the [commit log](https://github.com/outeredge-sh/outeredge/commits/main).
