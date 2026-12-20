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

Outeredge connects your agents to market data, economic calendars, public finance data, and news and newsletter research through MCP. Connect to `https://mcp.outeredge.sh/mcp` and **sign in with OAuth** when your client supports it. With OAuth there is no key to create or store. Dynamic client registration (DCR) is on, so clients that support it register themselves. A scoped [API key](#create-an-api-key) is only a fallback for a client that cannot sign in with OAuth. During the beta, access is limited to approved Outeredge accounts.

**Choose your client:** [Agent Plugins bundle](#agent-plugins-bundle) · [ChatGPT](#chatgpt) · [Claude](#claude) · [Claude Code](#claude-code) · [Codex](#codex) · [Hermes Agent](#hermes-agent) · [More tested OAuth clients](#more-clients-tested-with-oauth) · [Grok Build](#grok-build) · [Other MCP clients](#other-mcp-clients)

## ChatGPT

**Web:** If the private **Outer Edge** app is available to your ChatGPT account or workspace, open it in **Settings → Apps**, choose **Connect**, and sign in to Outeredge. Select **Outer Edge** in a chat and [check the connection](#check-the-connection).

**Desktop:** Sign in with the ChatGPT account that already has the private app. In a normal ChatGPT conversation, select **Outer Edge** and run the same check. The desktop chat path was tested on Fedora. Codex runs separately; adding an MCP server in Codex does not add it to ChatGPT chat.

The private app was tested on Web and Desktop. It is not a public marketplace listing or a self-service OAuth setup for arbitrary custom apps. If you do not have the app, use another client below. [OpenAI’s custom MCP guide](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt) covers eligible workspaces and app setup.

## Claude

For **Claude Desktop, claude.ai, and Cowork**, use a remote connector rather than Claude Desktop’s local MCP config file:

1. Go to **Customize → Connectors → Add → Custom → Web**. Name the connector **Outeredge** and enter `https://mcp.outeredge.sh/mcp`.
2. Keep the default **OAuth** sign-in. Leave the OAuth client ID and secret empty: Claude registers itself. Select **Add**, then **Connect**, and sign in to Outeredge in the browser window that opens.
3. Enable Outeredge under **Connectors** in your conversation.

A managed workspace may require an administrator to add the connector first. Fallback, only if your Claude plan or workspace does not offer OAuth for custom connectors, or the OAuth sign-in is refused: under **Sign-in method** select **API key**, [create a scoped Outeredge API key](#create-an-api-key), select **Authorization: Bearer** under **Send as**, and paste the key without the `Bearer` prefix. [Claude’s connector guide](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp)

## Agent Plugins bundle

[Install the Outeredge bundle](https://github.com/mercuryintelligence/outeredge/tree/main/plugins/outeredge) if you want the **workflow skill and MCP server together**. It follows [Agent Plugins v1](https://agent-plugins.org/specification): `plugin.json`, `mcp.json`, and `skills/` in one directory. Marketplace catalog files such as Codex’s `.agents/plugins/marketplace.json` are installer-specific, not the portable format. The skill is provisional; it does not grant data access. Sign in through your client after installing.

[Download the portable plugin ZIP](https://github.com/mercuryintelligence/outeredge/raw/refs/heads/main/dist/outeredge-agent-plugin.zip) for clients that install from a folder or prefer a native manifest when several are present. Extract it to get the `outeredge` folder. This archive contains the same portable manifests and skill, without the Claude-specific files.

Use the bundled server where your client offers sign-in for it. If the client requires a separate OAuth setup, use its documented method for the same server; do not keep two active Outeredge connections. If you only want tools, skip the plugin and use [standalone MCP](#other-mcp-clients). For clients that accept a skill upload, [download the skill preview ZIP](https://github.com/mercuryintelligence/outeredge/raw/refs/heads/main/skills/outeredge.zip). The ZIP is the skill only, not the plugin bundle.

### Other Agent Plugins clients

The [official compatibility list](https://agent-plugins.org/compatible-clients) covers both skills and remote MCP. The following are documented host installation routes for the same package; **they are not claims of a verified Outeredge plugin login**. Run local-path commands from a checkout of [the Outeredge repository](https://github.com/mercuryintelligence/outeredge).

| Client | Install the Outeredge bundle |
| --- | --- |
| GitHub Copilot CLI | `copilot plugin install mercuryintelligence/outeredge:plugins/outeredge` ([CLI reference](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-plugin-reference)). |
| VS Code (Copilot) | Run **Chat: Install Plugin from Source**, choose the local `plugins/outeredge` directory and the Copilot harness. VS Code can also discover Copilot CLI installs ([VS Code guide](https://code.visualstudio.com/docs/agent-customization/agent-plugins)). |
| Kiro IDE | In **Powers → Add Custom Power**, import the [bundle’s GitHub directory URL](https://github.com/mercuryintelligence/outeredge/tree/main/plugins/outeredge) ([Kiro guide](https://kiro.dev/docs/powers/installation/)). |
| OpenClaw | Extract the **portable plugin ZIP**, then `openclaw plugins install ./outeredge`. Verify that plugin inspection reports the Agent Plugins bundle format ([OpenClaw bundles](https://docs.openclaw.ai/plugins/bundles)). |
| Devin CLI | Extract the **portable plugin ZIP** into a folder you can keep, then `devin plugins install --local ./outeredge` ([Devin plugins](https://docs.devin.ai/cli/extensibility/plugins/overview)). |
| Google Antigravity | `agy plugin install ./plugins/outeredge` ([Antigravity plugins](https://antigravity.google/docs/plugins/)). |
| Command Code | `cmd plugins add ./plugins/outeredge`; use `cmd plugins list` to find the bundled server and `cmd mcp auth <server>` to sign in ([Command Code plugins](https://commandcode.ai/docs/plugins)). |
| Perplexity Computer | **Plugins → Add custom → Import plugin from GitHub**, then enter the [bundle’s GitHub directory URL](https://github.com/mercuryintelligence/outeredge/tree/main/plugins/outeredge) ([Perplexity guide](https://www.perplexity.ai/help-center/en/articles/2026100802-create-or-upload-a-custom-plugin)). |
| OpenHands | Use the plugin source `github:mercuryintelligence/outeredge/plugins/outeredge` ([OpenHands Agent Plugins](https://docs.openhands.dev/overview/agent-plugins)). |

The same standard also lists [Grok Bot](https://docs.grok.com/grok-bot/computer-and-apps), Cursor and NanoClaw. We do not yet publish a verified Outeredge bundle install path for these clients. **Grok Bot is not Grok Web or Grok Build**; a working Web connector does not verify the Bot plugin.

### Claude Code

In Claude Code:

```text
/plugin install outeredge --marketplace mercuryintelligence/outeredge
```

On earlier versions, run `/plugin marketplace add mercuryintelligence/outeredge`, then `/plugin install outeredge@outeredge`. Then sign in with OAuth: run `/mcp`, select **outeredge**, choose **Authenticate**, and finish the sign-in in your browser. The plugin ships a registered OAuth client and a local callback, so you need no API key and no environment variable. For MCP without the skill, add the server with the same registered OAuth client and sign in the same way:

```sh
claude mcp add --transport http --client-id 9d04ff0c-87ca-42e2-b269-c037f5046770 --callback-port 8766 outeredge https://mcp.outeredge.sh/mcp
```

Fallback only if OAuth sign-in is not possible on your machine: the [API-key setup](#other-mcp-clients) with a bearer header.

[Claude Code’s marketplace guide](https://code.claude.com/docs/en/plugins/create-marketplace) · [Claude Code’s MCP guide](https://code.claude.com/docs/en/mcp)

### Codex

To install the marketplace plugin and provisional skill:

```sh
codex plugin marketplace add mercuryintelligence/outeredge
codex plugin add outeredge@outeredge
```

Then sign in with OAuth: run `codex mcp login outeredge` and finish the sign-in in your browser. The packaged config carries no key. OAuth sign-in was verified in the Codex app on 2026-12-19; the `codex mcp login` path for the Codex CLI and plugin has not yet been tested end to end. For a standalone connection without the plugin, add the server by URL and sign in the same way:

```sh
codex mcp add outeredge --url https://mcp.outeredge.sh/mcp
codex mcp login outeredge
```

Fallback only if OAuth sign-in is not possible: [create a scoped API key](#create-an-api-key), set `OUTEREDGE_MCP_TOKEN` in the Codex process environment, and add this to its `config.toml`:

```toml
[mcp_servers.outeredge]
url = "https://mcp.outeredge.sh/mcp"
bearer_token_env_var = "OUTEREDGE_MCP_TOKEN"
```

Use either the plugin or a standalone connection, not both. [Codex’s MCP guide](https://learn.chatgpt.com/docs/extend/mcp?surface=cli)

## Hermes Agent

The commands below are the plugin-first route. We verified standalone OAuth in Hermes 1.0.7 (registration, a real tool call and refresh after expiry); the combined plugin and OAuth path has not yet been verified end to end.

**Install the plugin first** to enable the Outeredge workflow skill:

```sh
hermes plugins install mercuryintelligence/outeredge/plugins/outeredge --enable
```

**Authorize its MCP server** with the same name (`outeredge`), not a second connection:

```sh
hermes mcp add outeredge --url https://mcp.outeredge.sh/mcp --auth oauth
```

Complete consent in your browser. If the sign-in did not start, use `hermes mcp login outeredge`. Start a new session or run `/reload mcp`, then [check the connection](#check-the-connection). Hermes uses this same-name OAuth configuration in place of the package server configuration and keeps the plugin skill enabled. [Hermes plugin guide](https://hermesagent.com/docs/user-guide/features/plugins) · [MCP guide](https://hermesagent.com/docs/user-guide/features/mcp)

Use only the second step if you want MCP **without the plugin**. If your Hermes configuration offers client metadata discovery (CIMD) and it fails, set `oauth.cimd: false` for `mcp_servers.outeredge` to use the verified DCR route. For key-based setup, run the add command without `--auth oauth`, choose bearer-token authentication and supply a [scoped API key](#create-an-api-key).

## More clients tested with OAuth

Add `https://mcp.outeredge.sh/mcp` as a remote MCP server and sign in from the client. Where the client offers a choice, use automatic registration (DCR), not a manually registered client ID. After approving the connection, [run a test call](#check-the-connection).

- **OpenCode CLI:** add a remote server and use `opencode mcp auth outeredge` if it prompts for authentication. Login, a tool call and refresh were verified. [OpenCode MCP guide](https://opencode.ai/docs/mcp-servers)
- **GitHub Copilot CLI:** use `/mcp add`, choose HTTP and enter the URL without a bearer header. Sign in if prompted. Login, a tool call and reconnection were verified; refresh itself was not measured. This does not verify the VS Code editor integration. [Copilot CLI MCP guide](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-mcp-servers)
- **Goose:** add a remote Streamable HTTP extension in Goose and follow its OAuth prompt. Login, a tool call and refresh were verified. [Goose extensions guide](https://block.github.io/goose/docs/getting-started/using-extensions/)
- **Grok Web:** add Outeredge as a custom connector and complete sign-in. Login and a tool call were verified. This is separate from Grok Build and Grok Bot. [Grok connectors guide](https://docs.grok.com/grok/connectors)

## Grok Build

**Install the plugin in Agents Window:** extract the [portable ZIP](#agent-plugins-bundle) into `~/.cursor/plugins/local` so the manifest is at `~/.cursor/plugins/local/outeredge/plugin.json`. Reload Grok Build and check that Customize shows the skill and MCP server. Local plugin imports must be allowed. This is the [documented Grok Build import path](https://docs.grok.com/build/agents-window/plugins#test-plugins-locally), not an independently verified Outeredge install or login.

**Standalone MCP:** Grok Build supports remote Streamable HTTP. Add `https://mcp.outeredge.sh/mcp` and sign in with OAuth where Grok Build offers it. Fallback only if it does not: create a [scoped API key](#create-an-api-key) and provide it to the Grok process as `OUTEREDGE_MCP_TOKEN`:

- **Terminal UI:** use the [TOML example](https://github.com/mercuryintelligence/outeredge/blob/main/examples/mcp/grok-build.toml) in `~/.grok/config.toml`, then check `/mcps`.
- **Agents Window:** use the [JSON example](https://github.com/mercuryintelligence/outeredge/blob/main/examples/mcp/grok-build.json) in the MCP configuration available under **Customize**.

These templates follow the official [Terminal UI](https://docs.grok.com/build/features/mcp-servers) and [Agents Window](https://docs.grok.com/build/agents-window/mcp) formats. [Grok Web](#more-clients-tested-with-oauth) has a separate, verified connection. Grok Web does not verify Grok Build or Grok Bot.

## Other MCP clients

Use **remote Streamable HTTP** with the URL only, and sign in with OAuth when the client asks. A client that supports MCP authorization discovers the sign-in from the server and registers itself (DCR is on):

```json
{
  "mcpServers": {
    "outeredge": {
      "type": "http",
      "url": "https://mcp.outeredge.sh/mcp"
    }
  }
}
```

**Fallback for clients that cannot sign in with OAuth:** send a scoped API key as an **Authorization: Bearer** header. Start from the snippet below or the [client-specific config examples](https://github.com/mercuryintelligence/outeredge/tree/main/examples/mcp).

### Create an API key

1. Open [API keys in your Outeredge account](https://accounts.outeredge.sh/account/api-keys). In **Products and API keys**, open **API keys** and select **Create key**.
2. Select only the products this client needs and choose an expiry. A key cannot grant access beyond your account’s entitlements.
3. Copy the personal access token (PAT) when it appears; it is shown only once. Use your client’s secret store or a supported environment variable. Never commit a key to your config.

Example `.mcp.json` with the API-key fallback, for clients using this format:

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
10. The profile fields profile_type/day_type/open_type/single_prints are not computed.

### Public Finance

LCI = 0.40 Fiscal + 0.35 Monetary + 0.25 Plumbing, 250-row rolling z-scores (Fed rows include weekends, about 36 weeks), higher = looser, sd about 0.31, fixed bands, percentile_rank over all rows since 2022-01-01, recomputed each run (not point-in-time). Net liquidity = WALCL (Wednesday level carried to Tuesday) - TGA (DTS, next business day about 16:00 ET) - ON RRP (same day); the newest row can carry yesterday's TGA and RRP; change_1w compares with the latest row on or before 7 calendar days earlier. Units: rates in percent; raw fed_liquidity Fed_Total_Assets/TGA/Net_Liquidity are USD millions and RRP_Balance USD billions; _t/_b suffixes = trillions/billions; repo/RRP operation amounts USD; fiscal daily USD millions; auctions USD billions; Debt to the Penny USD; TIC *_b USD billions, negative = net foreign selling. Staleness: more than 4 calendar days, UTC (TIC 110, dealers/fails 17), no holiday calendar (Dec 28 and Jan 4 show stale until release); Fed/LCI have weekend rows, so limit counts calendar days. Rates: SOFR/BGCR/TGCR 08:00 ET, EFFR/OBFR 09:00 ET, next business day, each rate with its own as_of, never forward-filled (SOFR_Rate/EFFR_Rate in fed_liquidity rows are forward-filled up to 3 days; use reference_rates). Auctions: as-of = auction_date <= today; record_date is the issue date and can be in the future.

### Economic data

CPI/PPI YoY NSA, MoM SA, values in pp; Oct-25 CPI missing (shutdown), so Oct-26 YoY/Nov-25 MoM are missing, not zero; FMP US GDP qoq is SAAR; source_policy=best prefers official, no vintages except ALFRED; times UTC; staleness measured from the reference period.

## Check the connection

If your account or key has Market Data access, ask:

> Use Outeredge only. Call `discover_market_data` with `section="domains"` and return one domain from the response.

Check that the client used an Outeredge tool. If the server connects but the tool is missing, verify that the signed-in account (or the fallback key) includes Market Data. For more help, see [troubleshooting](https://docs.outeredge.sh/docs/platform-troubleshooting). For beta help, open an issue on [this repository](https://github.com/mercuryintelligence/outeredge/issues) or ask in the Discord beta `#problems-and-tips` channel (use `/issue` there to file it).

<!-- END: OUTEREDGE-CONNECTION-GUIDE -->

## About this repository

- [Plugins and workflow skill source](plugins/outeredge/): manifests and the provisional skill shared by Claude Code and Codex.
- [Client config examples](examples/mcp/): OAuth examples (URL-only, and Claude Code with the registered client) first, then API-key fallback templates for Antigravity, Gemini CLI, Grok Build, Hermes Agent, OpenClaw and VS Code.
- [Connection guide source](docs/connect-a-client.md): the shared Markdown for this README and the public documentation. Run `python3 scripts/sync-connection-guide.py` after editing it.
- [Release process](RELEASING.md) · [Changelog](CHANGELOG.md) · [Report a bug](https://github.com/mercuryintelligence/outeredge/issues/new)
