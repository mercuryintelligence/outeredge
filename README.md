<p align="center">
  <a href="https://outeredge.sh">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="assets/brand/outeredge-lockup-white.svg">
      <img src="assets/brand/outeredge-lockup-dark.svg" alt="Outeredge" width="216">
    </picture>
  </a>
</p>

<p align="center">
  <a href="https://outeredge.sh">Website</a> ·
  <a href="https://docs.outeredge.sh">Documentation</a> ·
  <a href="https://github.com/mercuryintelligence/outeredge/releases">Releases</a>
</p>

<!-- BEGIN: OUTEREDGE-CONNECTION-GUIDE -->

# Connect a client

Outeredge connects your agents to market data, economic calendars, public finance data, and news and newsletter research through MCP. Connect to `https://mcp.outeredge.sh/mcp` with a scoped API key, or sign in with OAuth: dynamic client registration (DCR) is on, so clients that support it can register a client and sign you in natively. During the beta, access is limited to approved Outeredge accounts.

**Choose your client:** [ChatGPT](#chatgpt) · [Claude](#claude) · [Claude Code](#claude-code) · [Codex](#codex) · [Hermes Agent](#hermes-agent) · [Grok Build (not yet tested)](#grok-build) · [Other MCP clients](#other-mcp-clients)

## ChatGPT

**Web:** If the private **Outer Edge** app is available to your ChatGPT account or workspace, open it in **Settings → Apps**, choose **Connect**, and sign in to Outeredge. Select **Outer Edge** in a chat and [check the connection](#check-the-connection).

**Desktop:** Sign in with the ChatGPT account that already has the private app. In a normal ChatGPT conversation, select **Outer Edge** and run the same check. The desktop chat path was tested on Fedora. Codex runs separately; adding an MCP server in Codex does not add it to ChatGPT chat.

The private app was tested on Web and Desktop. It is not a public marketplace listing or a self-service OAuth setup for arbitrary custom apps. If you do not have the app, use another client below. [OpenAI’s custom MCP guide](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt) covers eligible workspaces and app setup.

## Claude

For **Claude Desktop, claude.ai, and Cowork**, use a remote connector rather than Claude Desktop’s local MCP config file:

1. Go to **Customize → Connectors → Add → Custom → Web**. Name the connector **Outeredge** and enter `https://mcp.outeredge.sh/mcp`.
2. Under **Sign-in method**, select **API key** (OAuth through dynamic registration is also available where your plan offers it). [Create a scoped Outeredge API key](#create-an-api-key).
3. Under **Send as**, select **Authorization: Bearer** and paste the key without the `Bearer` prefix. Select **Add**, then enable Outeredge under **Connectors** in your conversation.

A managed workspace may require an administrator to add the connector first. The API key path does not require an OAuth client ID or secret. OAuth through dynamic client registration is on for clients that support it; where your Claude plan or workspace does not offer OAuth for custom connectors, use the API key path above. [Claude’s connector guide](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp)

## Plugins

The Claude Code and Codex plugins bundle the connection configuration with a **provisional workflow skill**. The skill is optional when using standalone MCP; it is still being developed and does not grant data access. For a client that accepts skill uploads, such as Claude, [download the current preview ZIP](https://github.com/mercuryintelligence/outeredge/raw/refs/heads/main/skills/outeredge.zip) and [upload it as a skill](https://support.claude.com/en/articles/12512180-use-skills-in-claude). Connect to MCP separately.

### Claude Code

In Claude Code:

```text
/plugin install outeredge --marketplace mercuryintelligence/outeredge
```

On earlier versions, run `/plugin marketplace add mercuryintelligence/outeredge`, then `/plugin install outeredge@outeredge`. Set `OUTEREDGE_MCP_TOKEN` to a [scoped API key](#create-an-api-key) in the Claude Code process environment before connecting: the packaged plugin is configured to send it as a bearer header. OAuth sign-in through dynamic client registration is also available in clients that support it (not yet tested end to end in Claude Code). For MCP without the skill, the [standalone setup](#other-mcp-clients) with an API key is supported as well.

[Claude Code’s marketplace guide](https://code.claude.com/docs/en/plugins/create-marketplace) · [Claude Code’s MCP guide](https://code.claude.com/docs/en/mcp)

### Codex

To install the marketplace plugin and provisional skill:

```sh
codex plugin marketplace add mercuryintelligence/outeredge
codex plugin add outeredge@outeredge
```

The packaged Codex plugin config carries no auth field and does not authenticate with an API key; use a standalone MCP connection with an API key instead, or OAuth sign-in in the Codex app where offered. For a standalone MCP connection in Codex CLI or the Codex app, [create a scoped API key](#create-an-api-key). Set `OUTEREDGE_MCP_TOKEN` in the Codex process environment and add this to its `config.toml`:

```toml
[mcp_servers.outeredge]
url = "https://mcp.outeredge.sh/mcp"
bearer_token_env_var = "OUTEREDGE_MCP_TOKEN"
```

Use either the plugin or a standalone connection, not both. [Codex’s MCP guide](https://learn.chatgpt.com/docs/extend/mcp?surface=cli)

## Hermes Agent

Create a [scoped API key](#create-an-api-key), then run:

```sh
hermes mcp add outeredge --url https://mcp.outeredge.sh/mcp
```

When prompted for authentication, choose bearer-token authentication and paste the key. Hermes stores the token separately from its YAML configuration. Start a new chat or run `/reload mcp`, then [check the connection](#check-the-connection).

Hermes signs in natively with OAuth through dynamic client registration (DCR is on server-side), including refresh after the access token expires, which needs no browser. Or use the API key above. [Hermes MCP guide](https://hermesagent.com/docs/user-guide/features/mcp)

## Grok Build

The Outeredge connection has not yet been tested end to end in Grok Build. Grok Build supports remote Streamable HTTP. For a manual API-key setup, create a [scoped API key](#create-an-api-key) and provide it to the Grok process as `OUTEREDGE_MCP_TOKEN`:

- **Terminal UI:** use the [TOML example](https://github.com/mercuryintelligence/outeredge/blob/main/examples/mcp/grok-build.toml) in `~/.grok/config.toml`, then check `/mcps`.
- **Agents Window:** use the [JSON example](https://github.com/mercuryintelligence/outeredge/blob/main/examples/mcp/grok-build.json) in the MCP configuration available under **Customize**.

These templates follow the official [Terminal UI](https://docs.grok.com/build/features/mcp-servers) and [Agents Window](https://docs.grok.com/build/agents-window/mcp) formats. [Grok chat custom connectors](https://docs.grok.com/grok/connectors) are separate and have not yet been qualified for Outeredge.

## Other MCP clients

Use **remote Streamable HTTP** with an **Authorization: Bearer** header. Start from the snippet below or the [client-specific config examples](https://github.com/mercuryintelligence/outeredge/tree/main/examples/mcp). Client support for remote MCP does not imply support for the same OAuth flow.

### Create an API key

1. Open [API keys in your Outeredge account](https://accounts.outeredge.sh/account/api-keys). In **Products and API keys**, open **API keys** and select **Create key**.
2. Select only the products this client needs and choose an expiry. A key cannot grant access beyond your account’s entitlements.
3. Copy the personal access token (PAT) when it appears; it is shown only once. Use your client’s secret store or a supported environment variable. Never commit a key to your config.

Example `.mcp.json` for clients using this format:

```json
{
  "mcpServers": {
    "outeredge": {
      "type": "http",
      "url": "https://mcp.outeredge.sh/mcp",
      "headers": {
        "Authorization": "Bearer ${OUTEREDGE_MCP_TOKEN}"
      }
    }
  }
}
```

The filename, transport key, and variable syntax vary. For Pi, for example, use the installed client’s MCP configuration and check the connection in `/mcp`. Consult your client’s documentation before copying a template.

## Reading the data: ambiguities to know

The services publish some fields whose names overlap or whose conventions differ. The recorded readings below are taken as written from the quant audits.

### Market Data

1. regime_label is a range rule (range/20d ADR <=0.75 / >1.25); hmm_regime is a separate 3-state HMM on daily Garman-Klass log-RV over UTC days; they can disagree, so "Normal" with "Spike-Rising" is not a contradiction. Lean (MMD-6408) proves only the HMM relabel invariants, not that the labels are right.
2. expansion_probability_pct = P(next day in Normal-Rising or Spike-Rising); under Spike-Rising it measures persistence.
3. "Compressed" exists in both vocabularies; the low-variance fallback is served today without a fallback_reason (in snapshots the served value reads "unknown") — marking it fallback_reason=low_variance is planned.
4. Day definitions: hmm = last completed UTC day; regime_label/RV = exchange trade date; options = settlement trade date.
5. RV annualized over 252 days; IV is ACT/365F, so comparisons are approximate.
6. *_pct are 0-100, *_fraction are decimals; rv_percentile_pct ranks against the 20 newest prior values; switch_risk_pct is provisional.
7. Options selectors: front = earliest stored expiry, maybe a weekly; nth:N counts every expiry; YYYY-MM is the option's expiry month (ZN quarterlies expire the month before).
8. Options "live" = latest due settlement, live until 22:30 CT the next trading day, not intraday IV.
9. On weekends, freshness: fresh is relative to the closed market.
10. The profile fields profile_type/day_type/open_type/texture/single_prints are not computed.

### Public Finance

LCI = 0.40 Fiscal + 0.35 Monetary + 0.25 Plumbing, 250-row rolling z-scores (Fed rows include weekends, about 36 weeks), higher = looser, sd about 0.31, fixed bands, percentile_rank over all rows since 2022-01-01, recomputed each run (not point-in-time). Net liquidity = WALCL (Wednesday level carried to Tuesday) - TGA (DTS, next business day about 16:00 ET) - ON RRP (same day); the newest row can carry yesterday's TGA and RRP; change_1w compares with the latest row on or before 7 calendar days earlier. Units: rates in percent; raw fed_liquidity Fed_Total_Assets/TGA/Net_Liquidity are USD millions and RRP_Balance USD billions; _t/_b suffixes = trillions/billions; repo/RRP operation amounts USD; fiscal daily USD millions; auctions USD billions; Debt to the Penny USD; TIC *_b USD billions, negative = net foreign selling. Staleness: more than 4 calendar days, UTC (TIC 110, dealers/fails 17), no holiday calendar (Dec 28 and Jan 4 show stale until release); Fed/LCI have weekend rows, so limit counts calendar days. Rates: SOFR/BGCR/TGCR 08:00 ET, EFFR/OBFR 09:00 ET, next business day, each rate with its own as_of, never forward-filled (SOFR_Rate/EFFR_Rate in fed_liquidity rows are forward-filled up to 3 days; use reference_rates). Auctions: as-of = auction_date <= today; record_date is the issue date and can be in the future.

### Economic data

CPI/PPI YoY NSA, MoM SA, values in pp; Oct-25 CPI missing (shutdown), so Oct-26 YoY/Nov-25 MoM are missing, not zero; FMP US GDP qoq is SAAR; source_policy=best prefers official, no vintages except ALFRED; times UTC; staleness measured from the reference period.

## Check the connection

If your account or key has Market Data access, ask:

> Use Outeredge only. Call `discover_market_data` with `section="domains"` and return one domain from the response.

Check that the client used an Outeredge tool. If the server connects but the tool is missing, verify that the signed-in account or key includes Market Data. For more help, see [troubleshooting](https://docs.outeredge.sh/docs/platform-troubleshooting). For beta help, open an issue on [this repository](https://github.com/mercuryintelligence/outeredge/issues) or ask in the Discord beta `#problems-and-tips` channel (use `/issue` there to file it).

<!-- END: OUTEREDGE-CONNECTION-GUIDE -->

## About this repository

- [Plugins and workflow skill source](plugins/outeredge/): manifests and the provisional skill shared by Claude Code and Codex.
- [Client config examples](examples/mcp/): examples for Antigravity, Gemini CLI, Grok Build, Hermes Agent, OpenClaw and VS Code.
- [Connection guide source](docs/connect-a-client.md): the shared Markdown for this README and the public documentation. Run `python3 scripts/sync-connection-guide.py` after editing it.
- [Release process](RELEASING.md) · [Changelog](CHANGELOG.md) · [Report a bug](https://github.com/mercuryintelligence/outeredge/issues/new)
