---
title: Outeredge Troubleshooting
description: Fix MCP connection, sign-in, Claude plugin and connector, and stale-data issues.
nav_order: 6
publish: true
---

# Outeredge Troubleshooting

Use this page when Outeredge tools are missing, sign-in fails, the Claude Desktop connector does not connect, or data appears stale.

## MCP connection issues

Use this page when your client cannot see Outeredge tools or the server does not respond.

### Checks

1. Confirm one Outeredge server points at `https://mcp.outeredge.sh/mcp` (`claude mcp list` in Claude Code, `codex mcp list` in Codex, **Customize → Connectors** in claude.ai and Claude Desktop).
2. Restart the client after changing MCP config.
3. Confirm you are signed in: in Claude Code run `/mcp` and check the Outeredge server; in Claude Desktop the connector shows as connected.
4. If your account exposes a health check tool for that service, run it.

### Common causes

- Client was not restarted after install.
- Sign-in not completed, or the session expired.
- Project/user scope mismatch in Claude Code.

### Related

[[troubleshooting|Sign-in issues]]

## Sign-in issues

OAuth sign-in is the default in every client: add the URL and sign in; clients register themselves through dynamic client registration. A scoped API key (PAT) is only a fallback for a client that cannot sign in with OAuth; see [Connect a client](connect-a-client.md).

### Symptoms

- Tools are visible but calls fail with an authorization error.
- The client asks you to authenticate again.
- The browser sign-in completes but the client does not connect.

### Fixes

- Claude Code: run `/mcp`, select **outeredge**, and choose **Authenticate** (or **Re-authenticate**) to sign in again with OAuth. Update the plugin first (`/plugin update outeredge@outeredge`) if an older install sends an `Authorization` header: the current plugin signs in with OAuth and needs no `OUTEREDGE_MCP_TOKEN`.
- Claude Code: if you added the server by hand with a bearer header you no longer use, remove it and add it again with the registered OAuth client (`claude mcp add --transport http --client-id 9d04ff0c-87ca-42e2-b269-c037f5046770 --callback-port 8766 outeredge https://mcp.outeredge.sh/mcp`), then sign in with OAuth.
- Codex: check that `codex mcp list` shows `outeredge`, then run `codex mcp login outeredge` to sign in again with OAuth. After the sign-in, quit Codex and open it again. In the CLI, quit every open Codex session and start Codex again. Then run `/mcp`: it lists the Outeredge server. If the tools are still missing, check that Codex has only one Outeredge server: either the plugin or a standalone connection, not both. If you use the API-key fallback, make sure `OUTEREDGE_MCP_TOKEN` is available to the Codex process and has not expired or been revoked.
- API-key fallback in any client: restart the client after setting the token so it picks up the environment variable.
- claude.ai and Claude Desktop: open **Customize → Connectors**, disconnect Outeredge, and connect again.
- Confirm your Outeredge account has access to Outeredge data.

> **Warning:** Never paste sign-in tokens into chat, docs, screenshots, or logs.

## Claude Desktop and claude.ai troubleshooting

Install the Outeredge plugin from **Customize → Plugins** (see [Connect a client](connect-a-client.md#claude)). The plugin brings the Outeredge connector; you finish its setup and sign in with OAuth. A bare custom connector is the fallback.

### Plugin or marketplace is refused

- Check the repository is exactly `outeredge-sh/outeredge` under **Add marketplace → Add from a repository**.
- In a Team or Enterprise organization, an admin may restrict marketplace sources; ask them to allow the repository.

### Connector does not connect

- Confirm Claude Desktop is up to date.
- On the plugin's connector, choose **Finish setup** and keep the defaults (**OAuth**, **Automatic registration (DCR)**).
- Check the address is exactly `https://mcp.outeredge.sh/mcp`.
- Remove the connector and add it again, then complete the browser sign-in.

### Tools do not appear

- Restart Claude Desktop.
- Confirm the connector is enabled for the chat (the tools menu in the message box).

The skill does not grant access to data; the signed-in connection does.

## Stale or missing data

Outeredge analysis should always be based on fresh tool calls. If data looks stale or unavailable, check freshness before interpreting the result.

### Checks

- Market data: run `check_markets_health` and compare timestamps in tool output.
- PubFinance: read the freshness section of `discover_public_finance`.
- Econ data: run `query_economic_quality`.
- Newsletters/articles: inspect `published_at`; archive search is relevance-ranked, not recency-ranked.

### Common pitfalls

- Treating earlier conversation data as live.
- Using newsletter archive hits as if they are current headlines.
- Ignoring holidays/weekends or source update schedules.

### Related

[[workflows|Newsletter and research workflow]]
