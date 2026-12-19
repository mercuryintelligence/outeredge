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

Hermes offers browser OAuth through dynamic client registration (DCR is on server-side); sign-in depends on the client's OAuth flow and has not yet been tested end to end for Hermes. Or use the API key above. [Hermes MCP guide](https://hermesagent.com/docs/user-guide/features/mcp)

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
