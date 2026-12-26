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
  <a href="https://github.com/outeredge-sh/outeredge/releases">Releases</a>
</p>

# Outeredge

Outeredge gives your AI assistant market, economic, public finance and news data, and a skill that shows it how to use them well. It is read-only and never places orders.

## Start here

1. **Connect your assistant.** Find your client in [Install and update](#install-and-update). Where it takes a plugin, install the plugin: it brings the connection and the skill together.
2. **Run the setup.** Say `outeredge setup`. Your assistant asks three short questions about the markets you follow and how you work. You can skip any of them. Your answers are saved only on your device, and only if you agree.
3. **Ask for a tour.** Say `Give me a tour of what the Outeredge connector offers`.
4. **Ask your first question.** For example, `Give me a morning brief`.

**Your client has no skill?** Skip the setup and paste this instead:

> Use the Outeredge tools. Read their guides first, then give me a short tour of what I can ask, with one example question for each area.

### Go further

- [The Outeredge skill](plugins/outeredge/skills/outeredge/SKILL.md): the instructions your assistant follows, in plain text. Read it to know what to expect from your agent.
- [Workflows](docs/workflows.md): what you can ask for, each with an example prompt.
- [Troubleshooting](docs/troubleshooting.md): what to do when something does not work.

<!-- BEGIN: OUTEREDGE-CONNECTION-GUIDE -->

# Connect a client

Outeredge connects your agents to market data, economic calendars, public finance data, and news and newsletter research through MCP. Where your client takes a plugin, **install the Outeredge plugin**: it brings the Outeredge skill and the connection to `https://mcp.outeredge.sh/mcp`. Then **sign in with OAuth**, the default in every client: sign in to your Outeredge account in the browser and you are connected, with no key to create or store. A bare MCP connection to the same URL is the fallback where a plugin is not available. Dynamic client registration (DCR) is on, so clients that support it register themselves. A scoped [API key](#create-an-api-key) is only a fallback for a client that cannot sign in with OAuth. During the beta, access is limited to approved Outeredge accounts.

**Choose your client:** [ChatGPT](#chatgpt) · [Claude](#claude) · [Claude Code](#claude-code) · [Codex app](#codex-app) · [Codex CLI](#codex-cli) · [Hermes Agent](#hermes-agent) · [GitHub Copilot CLI](#github-copilot-cli) · [VS Code (Copilot)](#vscode-copilot) · [Grok Build](#grok-build) · [Grok web](#grok-web) · [Antigravity CLI](#antigravity-cli) · [OpenCode](#opencode) · [OpenClaw](#openclaw) · [Pi](#pi) · [Other MCP clients](#other-mcp-clients)

Every harness section follows [the client guide template](https://github.com/outeredge-sh/outeredge/blob/main/docs/guide-template.md): a status line, numbered steps with the exact action and **Expected:** result, OAuth first, and the official vendor MCP configuration page as its final line. An API-key route appears only under a **Fallback: API key** heading after the OAuth steps.

## Install and update

OAuth sign-in is the default in every client below; an API key is only a fallback. Plugins and skills install from this repository, so updates come from GitHub. **Verified** means we tested the OAuth sign-in end to end in that client on the date shown.

[//]: # (BEGIN CLIENT-TABLE, generated from docs/harnesses.json by scripts/build-packages.py)

| Client | Install | Update | OAuth sign-in | Last verified |
| --- | --- | --- | --- | --- |
| [ChatGPT](#chatgpt) (Web, Desktop) | [Plugin ZIP](https://github.com/outeredge-sh/outeredge/raw/refs/heads/main/skills/outeredge-plugin.zip): **Plugins → Add ZIP file**; private **Outer Edge** app: **Settings → Apps → Connect** | Plugin: download the ZIP again, then **Upload new version**. App: hosted | Supported by the client, not yet verified with Outeredge | Not yet |
| [Claude](#claude) (claude.ai, Desktop, Cowork) | **Customize → Plugins → Add → Add marketplace → Add from a repository** `outeredge-sh/outeredge`, add **outeredge**, then **Finish setup** and sign in | Connector: hosted. Plugin: from the marketplace in **Customize → Plugins** | Supported by the client, not yet verified with Outeredge | Not yet |
| [Claude Code](#claude-code) | `/plugin install outeredge --marketplace outeredge-sh/outeredge`, then `/mcp` → **Authenticate** | Turn on auto-update in `/plugin` → **Marketplaces**, or run `claude plugin update outeredge@outeredge` | Supported by the client, not yet verified with Outeredge | Not yet |
| [Codex app](#codex-app) | Outeredge plugin from the `outeredge-sh/outeredge` marketplace, then **Authenticate** | `codex plugin marketplace upgrade outeredge` | Supported by the client, not yet verified with Outeredge | Not yet |
| [Codex CLI](#codex-cli) | `codex plugin marketplace add outeredge-sh/outeredge`, `codex plugin add outeredge@outeredge`, `codex mcp login outeredge` | `codex plugin marketplace upgrade outeredge` | Supported by the client, not yet verified with Outeredge | Not yet |
| [Hermes Agent](#hermes-agent) | `hermes mcp add outeredge --url https://mcp.outeredge.sh/mcp --auth oauth`, then sign in; skill: [generic route](#add-the-skill) | Skill: `DISABLE_TELEMETRY=1 npx skills update` | Verified (Hermes v1.0.7, MCP only) | 2026-12-19 |
| [GitHub Copilot CLI](#github-copilot-cli) | `copilot plugin marketplace add outeredge-sh/outeredge`, then `copilot plugin install outeredge@outeredge` | `copilot plugin update outeredge` | Supported by the client, not yet verified with Outeredge | Not yet |
| [VS Code (Copilot)](#vscode-copilot) | Open `vscode://chat-plugin/install?source=outeredge-sh%2Fouteredge&plugin=outeredge`, then **Authenticate** on the server | **Chat: Update Plugins** | Supported by the client, not yet verified with Outeredge | Not yet |
| [Grok Build](#grok-build) | Add the URL under **Customize** (Agents Window) or in `~/.grok/config.toml`; skill: [generic route](#add-the-skill) | Skill: `DISABLE_TELEMETRY=1 npx skills update` | Supported by the client, not yet verified with Outeredge | Not yet |
| [Grok web](#grok-web) | **grok.com → Connect apps → Add a custom connector**, name **Outeredge** and the URL, then sign in | Hosted, nothing to update | Verified (grok.com, hosted) | 2026-12-21 |
| [Antigravity CLI](#antigravity-cli) | `agy mcp add --type http outeredge https://mcp.outeredge.sh/mcp`, then `/mcp` → **Authenticate**; skill: [generic route](#add-the-skill) | Skill: `DISABLE_TELEMETRY=1 npx skills update` | Supported by the client, not yet verified with Outeredge | Not yet |
| [OpenCode](#opencode) | Add the URL as a `remote` MCP server, then `opencode mcp auth outeredge`; skill: [generic route](#add-the-skill) | Skill: `DISABLE_TELEMETRY=1 npx skills update` | Verified (OpenCode CLI 1.19.6, MCP only) | 2026-12-20 |
| [OpenClaw](#openclaw) | `openclaw plugins install outeredge --marketplace outeredge-sh/outeredge`, then `openclaw mcp login outeredge` | Stop the Gateway, `openclaw plugins update outeredge`, start it again | Supported by the client, not yet verified with Outeredge | Not yet |
| [Any other agent](#other-mcp-clients) (Devin, Kiro, OpenHands, Amp, …) | Add the URL as a remote MCP server and sign in; skill: [generic route](#add-the-skill) | Skill: `DISABLE_TELEMETRY=1 npx skills update` | Depends on the client | Not yet |

[//]: # (END CLIENT-TABLE)

## ChatGPT

**Status:** Supported by the client, not yet verified with Outeredge for the plugin ZIP. The private **Outer Edge** app connection below was reported working for a real read in ChatGPT chat (2026-12-19, outeredge a9bbe0c #133, confirmed again by the operator, PROGRAM-95 seq55; client builds not recorded).

ChatGPT on the web installs plugins from a ZIP file. The Outeredge plugin brings the Outeredge skill and the Outeredge connection together, and you sign in with OAuth. In a managed workspace, an owner or admin may need to allow plugin uploads first.

1. Download the [Outeredge plugin ZIP](https://github.com/outeredge-sh/outeredge/raw/refs/heads/main/skills/outeredge-plugin.zip). **Expected:** `outeredge-plugin.zip` is saved on your computer.
2. In ChatGPT on the web, open **Plugins**, select **Add ZIP file**, and choose the downloaded `outeredge-plugin.zip`. **Expected:** the **outeredge** plugin appears in your plugins. An uploaded ZIP is a copy: it does not update by itself.
3. Open the **outeredge** plugin and connect its Outeredge app; sign in to your Outeredge account in the browser when prompted. **Expected:** the Outeredge connection shows as connected.
4. In a chat, select the plugin and run the [connection check](#check-the-connection) prompt. **Expected:** the response lists one Outeredge market-data domain from `discover_market_data`, and the tool call is from Outeredge.
5. To update, download the ZIP again (step 1) and choose **Upload new version** on the plugin's details. **Expected:** the plugin shows the new version.

**Skill/plugin route:** the plugin ZIP (steps 1 and 2) includes the skill. In a local agent that supports skills, install the Outeredge skill with `DISABLE_TELEMETRY=1 npx skills add outeredge-sh/outeredge --skill outeredge`.

### Fallback: connector without the plugin (ChatGPT)

If your account has the private **Outer Edge** app, open **Settings → Apps**, select **Outer Edge**, choose **Connect**, and sign in in the browser. **Expected:** the app shows as connected (a real read was reported working in ChatGPT chat, 2026-12-19). Codex runs separately; adding an MCP server in Codex does not add it to ChatGPT chat.

### Fallback: API key (ChatGPT)

The ChatGPT routes above use OAuth and do not expose a self-service API-key route. If your account cannot use OAuth, use [Other MCP clients](#other-mcp-clients) with a client that supports the fallback.

Official documentation: [OpenAI: Plugins in ChatGPT](https://help.openai.com/en/articles/20001256-plugins-in-chatgpt)

## Claude

**Status:** Supported by the client, not yet verified with Outeredge (operator walk-through of the plugin route reported 2026-12-23, PROGRAM-80; client version not recorded).

For **claude.ai, Claude Desktop and Cowork**, install the Outeredge plugin from its marketplace repository. The plugin brings the Outeredge skill and the Outeredge connector together; you then sign in with OAuth. Plugins are available on all Claude plans. A bare connector without the plugin is the fallback below.

1. Open **Customize** and select the **Plugins** tab (on the web: `claude.ai/customize`). **Expected:** the Plugins tab opens with an **Add** button.
2. Click **Add**, select **Add marketplace**, choose **Add from a repository**, and enter `outeredge-sh/outeredge`. **Expected:** the Outeredge marketplace is added and the **outeredge** plugin appears in the plugin list. If your organization restricts marketplace sources, Claude refuses the repository; ask your admin to allow it.
3. Open the **outeredge** plugin in the list and click **Add**. **Expected:** the plugin is installed with the Outeredge skill and the Outeredge connector.
4. On the plugin's Outeredge connector, click **Finish setup** (or **Add**). **Expected:** the custom connector form opens with the server URL `https://mcp.outeredge.sh/mcp` filled in.
5. Keep the defaults: **Sign-in method** **OAuth**, with **Automatic registration (DCR)**. Confirm with **Add**, then **Connect**. **Expected:** a browser window opens on the Outeredge sign-in page.
6. Sign in to your Outeredge account and approve access. **Expected:** the Outeredge connector shows as connected.
7. In a new conversation, enable Outeredge under **Connectors** and run the [connection check](#check-the-connection) prompt. **Expected:** the response lists one Outeredge market-data domain from `discover_market_data`.

**Skill/plugin route:** the plugin from the `outeredge-sh/outeredge` marketplace (steps 1 to 3) includes the skill. Without the plugin, upload the [Outeredge skill ZIP](https://github.com/outeredge-sh/outeredge/raw/refs/heads/main/skills/outeredge.zip) as a skill.

### Fallback: connector without the plugin (Claude)

Use this only if your workspace does not allow the plugin ([Claude: custom connectors using remote MCP](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp)). Team and Enterprise owners first add the connector in **Organization settings → Connectors → Add → Custom → Web**.

1. On the connectors page, click **+ Add**, then **Add custom connector**, enter `https://mcp.outeredge.sh/mcp`, click **Continue**, and name it **Outeredge**. **Expected:** Claude shows the sign-in options it detected.
2. Keep **Sign-in method** on **OAuth** with **Automatic registration (DCR)**, click **Add**, then **Connect**, and sign in in the browser. **Expected:** the connector shows as connected.

### Fallback: API key (Claude)

Only if OAuth sign-in is refused: in the connector form under **Sign-in method** select **API key**, [create a scoped Outeredge API key](#create-an-api-key), select **Authorization: Bearer** under **Send as**, and paste the key without the `Bearer` prefix.

Official documentation: [Claude: Use plugins in Claude](https://support.claude.com/en/articles/13837440-use-plugins-in-claude)

## Claude Code

**Status:** Supported by the client, not yet verified with Outeredge. The plugin 1.0.1 install and OAuth sign-in passed in the operator test reported 2026-12-23 (PROGRAM-80); the Claude Code version was not recorded, so the table stays documented.

The Claude Code plugin bundles the connection configuration with a **provisional workflow skill**. The skill is optional when using standalone MCP; it is still being developed and does not grant data access.

1. In Claude Code, install the plugin from the Outeredge marketplace: `/plugin install outeredge --marketplace outeredge-sh/outeredge`. On earlier versions, run `/plugin marketplace add outeredge-sh/outeredge`, then `/plugin install outeredge@outeredge`. **Expected:** Claude Code installs the `outeredge` plugin.
2. Run `/mcp`, select **outeredge**, choose **Authenticate**, and finish the sign-in in your browser. **Expected:** **outeredge** shows as connected in `/mcp`. The plugin ships a registered OAuth client and a local callback, so you need no API key and no environment variable.
3. Run the [connection check](#check-the-connection) prompt. **Expected:** the response lists one Outeredge market-data domain from `discover_market_data`.
4. Optional standalone MCP without the skill: run `claude mcp add --transport http --client-id 9d04ff0c-87ca-42e2-b269-c037f5046770 --callback-port 8766 outeredge https://mcp.outeredge.sh/mcp`, then run `/mcp`, select **outeredge**, choose **Authenticate**, and finish the browser sign-in. **Expected:** **outeredge** connects with the same registered OAuth client.
5. Turn on auto-update for **outeredge** in `/plugin` → **Marketplaces**, or update now with **Update now** on the **Installed** tab, or run `claude plugin update outeredge@outeredge` in your shell. **Expected:** future plugin releases install automatically, or the update installs at once.

**Skill/plugin route:** plugin install (step 1: `/plugin install outeredge --marketplace outeredge-sh/outeredge`); the plugin bundles the Outeredge skill, so no separate skill install is needed.

### Fallback: API key (Claude Code)

Only if OAuth sign-in is not possible on your machine: use the [API-key setup](#create-an-api-key) and add a standalone server with an `Authorization: Bearer` header.

Official documentation: [Claude Code: MCP servers](https://code.claude.com/docs/en/mcp)

## Codex app

**Status:** Supported by the client, not yet verified with Outeredge (operator OAuth test recorded 2026-12-19; app version not recorded).

1. Install the Outeredge plugin: run `codex plugin marketplace add outeredge-sh/outeredge`, then `codex plugin add outeredge@outeredge`. In the app you can instead open **Plugins**, add the `outeredge-sh/outeredge` marketplace from GitHub, and add **outeredge**. **Expected:** the `outeredge` plugin is installed in Codex.
2. Open the Codex app **Settings**, then select **MCP servers**. **Expected:** the MCP servers list shows **outeredge** and marks that it requires OAuth.
3. Select **Authenticate** and finish the Outeredge sign-in in your browser. **Expected:** the server is marked authenticated.
4. Quit Codex, open it again, and type `/mcp` in the composer. **Expected:** `/mcp` lists the connected Outeredge server.
5. Run the [connection check](#check-the-connection) prompt in a conversation. **Expected:** the response lists one Outeredge market-data domain from `discover_market_data`.
6. To update the plugin, run `codex plugin marketplace upgrade outeredge`. **Expected:** the plugin updates to the latest release.
7. Optional standalone connection without the plugin: in **Settings → MCP servers**, select **Add server**, enter name `outeredge`, choose **Streamable HTTP**, enter `https://mcp.outeredge.sh/mcp`, save, select **Restart**, then **Authenticate**. Quit Codex and open it again. **Expected:** `/mcp` lists the standalone Outeredge server as connected. Use either the plugin or a standalone connection, not both.

**Skill/plugin route:** plugin install (step 1: `codex plugin marketplace add outeredge-sh/outeredge`, then `codex plugin add outeredge@outeredge`); the plugin bundles the connection and the provisional skill, so no separate skill install is needed.

### Fallback: API key (Codex app)

Only if OAuth sign-in is not possible: [create a scoped API key](#create-an-api-key), set `OUTEREDGE_MCP_TOKEN` in the Codex process environment, and add this to `~/.codex/config.toml` (the Codex app and Codex CLI share this file):

```toml
[mcp_servers.outeredge]
url = "https://mcp.outeredge.sh/mcp"
bearer_token_env_var = "OUTEREDGE_MCP_TOKEN"
```

Official documentation: [OpenAI: Model Context Protocol — Codex app](https://learn.chatgpt.com/docs/extend/mcp?surface=app)

## Codex CLI

**Status:** Supported by the client, not yet verified with Outeredge. OAuth sign-in passed in the operator test reported 2026-12-23 (PROGRAM-80); the client version was not recorded, so the table stays documented.

1. Install the Outeredge plugin: run `codex plugin marketplace add outeredge-sh/outeredge`, then `codex plugin add outeredge@outeredge`. **Expected:** the `outeredge` plugin is installed.
2. Sign in with OAuth: run `codex mcp login outeredge` and finish the sign-in in your browser. In a terminal without a local browser, add `--no-browser`, open the printed authorization URL, and paste the full redirect URL back into the terminal. **Expected:** the CLI reports that the Outeredge login succeeded.
3. Quit every open Codex session, start Codex again, and run `/mcp` in the TUI. **Expected:** `/mcp` lists **outeredge**.
4. Check the server list: run `codex mcp list`. **Expected:** **outeredge** is listed and authenticated.
5. Run the [connection check](#check-the-connection) prompt in a Codex CLI session. **Expected:** the response lists one Outeredge market-data domain from `discover_market_data`.
6. Optional standalone connection without the plugin: run `codex mcp add outeredge --url https://mcp.outeredge.sh/mcp`, then `codex mcp login outeredge`. Quit every open Codex session, start Codex again, and run `/mcp` in the TUI. **Expected:** `/mcp` lists the standalone Outeredge server. Use either the plugin or a standalone connection, not both.
7. To update the plugin, run `codex plugin marketplace upgrade outeredge`. **Expected:** the plugin updates to the latest release.

**Skill/plugin route:** plugin install (step 1: `codex plugin marketplace add outeredge-sh/outeredge`, then `codex plugin add outeredge@outeredge`); the plugin bundles the connection and the provisional skill, so no separate skill install is needed.

### Fallback: API key (Codex CLI)

Only if OAuth sign-in is not possible: [create a scoped API key](#create-an-api-key), set `OUTEREDGE_MCP_TOKEN` in the Codex process environment, and add this to `~/.codex/config.toml`:

```toml
[mcp_servers.outeredge]
url = "https://mcp.outeredge.sh/mcp"
bearer_token_env_var = "OUTEREDGE_MCP_TOKEN"
```

Official documentation: [OpenAI: Model Context Protocol — Codex CLI](https://learn.chatgpt.com/docs/extend/mcp?surface=cli)

## Hermes Agent

**Status:** Verified (Hermes v1.0.7, MCP only; 2026-12-19; PROGRAM-55, outeredge 855bdee).

1. Run `hermes mcp add outeredge --url https://mcp.outeredge.sh/mcp --auth oauth`. **Expected:** Hermes opens the Outeredge sign-in in the browser before it lists the tools.
2. Sign in to Outeredge in the browser. **Expected:** Hermes registers itself through dynamic client registration, completes the sign-in, and saves the connection without storing an API key. The OAuth path was verified in production with Hermes v1.0.7 on 2026-12-19 (through the interactive prompt of that version), including a token refresh after a real expiry.
3. Start a new chat, or run `/reload mcp`. **Expected:** Hermes loads the Outeredge server into the session.
4. Run the [connection check](#check-the-connection) prompt. **Expected:** the response lists one Outeredge market-data domain from `discover_market_data`.

**Skill/plugin route:** no plugin format; install the Outeredge skill with `DISABLE_TELEMETRY=1 npx skills add outeredge-sh/outeredge --skill outeredge -a hermes-agent`, or use [Add the skill](#add-the-skill) without `-a`.

### Fallback: API key (Hermes Agent)

Only if OAuth sign-in is not possible: [create a scoped API key](#create-an-api-key), run `hermes mcp add outeredge --url https://mcp.outeredge.sh/mcp` again, answer yes when Hermes asks whether the server needs authentication, and paste the key. Hermes stores it in `~/.hermes/.env` as `MCP_OUTEREDGE_API_KEY`.

Official documentation: [Hermes Agent: MCP](https://hermesagent.com/docs/user-guide/features/mcp)

## GitHub Copilot CLI

**Status:** Supported by the client, not yet verified with Outeredge for the plugin route. The standalone MCP server passed OAuth sign-in, a read and a reconnect in a second process (Copilot CLI 1.0.129, 2026-12-20, operator report, PROGRAM-95 seq55); token renewal was not shown.

1. Install the plugin: run `copilot plugin marketplace add outeredge-sh/outeredge`, then `copilot plugin install outeredge@outeredge`. **Expected:** `copilot plugin list` shows `outeredge@outeredge`.
2. If the Outeredge server is not already registered by the plugin, add it directly: `copilot mcp add --transport http outeredge https://mcp.outeredge.sh/mcp`. **Expected:** `copilot mcp list` shows the `outeredge` server.
3. Sign in with OAuth: in an interactive session run `/mcp auth outeredge`, which opens the Outeredge sign-in in the browser; the server reconnects when it finishes. **Expected:** the Outeredge server shows as authenticated and its tools are available.
4. Run the [connection check](#check-the-connection) prompt. **Expected:** the response lists one Outeredge market-data domain from `discover_market_data`.
5. Update the plugin with `copilot plugin update outeredge`. **Expected:** the latest Outeredge plugin is installed.

**Skill/plugin route:** plugin install (step 1: `copilot plugin marketplace add outeredge-sh/outeredge`, then `copilot plugin install outeredge@outeredge`); the plugin bundles the Outeredge skill, so no separate skill install is needed.

### Fallback: API key (GitHub Copilot CLI)

Only if OAuth sign-in is not possible: [create a scoped API key](#create-an-api-key), set `OUTEREDGE_MCP_TOKEN` in the environment, and add the server with the header:

```sh
copilot mcp add --transport http --header "Authorization: Bearer $OUTEREDGE_MCP_TOKEN" outeredge https://mcp.outeredge.sh/mcp
```

Official documentation: [GitHub Copilot CLI: Add MCP servers](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-mcp-servers)

## VSCode (Copilot)

**Status:** Supported by the client, not yet verified with Outeredge. OAuth sign-in passed in the operator test reported 2026-12-23 (PROGRAM-80); the VS Code and Copilot versions were not recorded, so the table stays documented.

1. Install the Outeredge plugin: open `vscode://chat-plugin/install?source=outeredge-sh%2Fouteredge&plugin=outeredge`. **Expected:** VS Code opens the plugin install prompt and installs **Outeredge**.
2. Open **Chat: Open Customizations** → **MCP Servers**; with Copilot selected, select **Add Server (+)** in the **User** group if the Outeredge server is not already listed, choose **HTTP (HTTP or Server-Sent Events)**, enter `https://mcp.outeredge.sh/mcp` with server ID `outeredge`, then select **Global** → **Copilot Global**. **Expected:** the Outeredge HTTP server appears under MCP Servers.
3. Select **Authenticate** (or follow the sign-in request when Copilot first uses the server) and sign in to Outeredge in the browser. **Expected:** the server shows as connected and authenticated.
4. Run the [connection check](#check-the-connection) prompt in Copilot Chat. **Expected:** the response lists one Outeredge market-data domain from `discover_market_data`.
5. Update the plugin with **Chat: Update Plugins**. **Expected:** the latest Outeredge plugin is installed.

**Skill/plugin route:** plugin install (step 1: `vscode://chat-plugin/install?source=outeredge-sh%2Fouteredge&plugin=outeredge`); the plugin bundles the Outeredge skill, so no separate skill install is needed.

### Fallback: API key (VSCode Copilot)

Only if OAuth sign-in is not possible: [create a scoped API key](#create-an-api-key), set `OUTEREDGE_MCP_TOKEN` in the environment, and merge [the VS Code example](https://github.com/outeredge-sh/outeredge/blob/main/examples/mcp/vscode.mcp.json) into `~/.copilot/mcp-config.json` (or a `.mcp.json` file at the workspace root). It sends the key as an `Authorization: Bearer` header. A prompted secret cannot be placed in an HTTP header.

Official documentation: [VS Code: Add and use MCP servers](https://code.visualstudio.com/docs/agent-customization/mcp-servers)

## Grok Build

**Status:** Supported by the client, not yet verified with Outeredge (the Agents Window was not available in the operator test reported 2026-12-23, PROGRAM-80).

Grok Build supports remote Streamable HTTP. The Terminal UI and the Agents Window configure MCP servers differently.

1. In the Terminal UI, add the remote HTTP server: `grok mcp add --transport http outeredge https://mcp.outeredge.sh/mcp`. **Expected:** Grok Build saves the server; `grok mcp list` shows `outeredge`.
2. Authenticate with OAuth: Grok Build triggers a browser OAuth flow on first use; alternatively open `/mcps` in the TUI, select `outeredge`, and press `i` to authenticate. **Expected:** the browser sign-in completes and the TUI stores the OAuth credentials under `~/.grok/mcp_credentials.json`.
3. Check connectivity: run `grok mcp doctor outeredge`. **Expected:** the doctor reports the server is reachable and lists its tools.
4. In the Agents Window, open **Customize**, add an MCP server with URL `https://mcp.outeredge.sh/mcp` (or add it to `~/.cursor/mcp.json` for all projects, or `.cursor/mcp.json` for one, using [the JSON example](https://github.com/outeredge-sh/outeredge/blob/main/examples/mcp/grok-build.json)), and complete the OAuth sign-in. **Expected:** the Outeredge server appears in Customize and connects. The Agents Window format is documented on the [Agents Window MCP page](https://docs.grok.com/build/agents-window/mcp).
5. Run the [connection check](#check-the-connection) prompt. **Expected:** the response lists one Outeredge market-data domain from `discover_market_data`.

**Skill/plugin route:** install the Outeredge skill with `DISABLE_TELEMETRY=1 npx skills add outeredge-sh/outeredge --skill outeredge`. Grok Build also has plugins (the **Marketplace** tab under `/plugins`, or a `[[marketplace.sources]]` entry in `~/.grok/config.toml`) and reads Claude Code marketplaces; the Outeredge plugin route there is not yet tested.

### Fallback: API key (Grok Build)

Only if OAuth sign-in is not possible: [create a scoped API key](#create-an-api-key), set `OUTEREDGE_MCP_TOKEN` in the Grok process environment, and use [the Terminal UI TOML example](https://github.com/outeredge-sh/outeredge/blob/main/examples/mcp/grok-build.toml) in `~/.grok/config.toml` or [the Agents Window JSON example](https://github.com/outeredge-sh/outeredge/blob/main/examples/mcp/grok-build.json). Both examples send the key as an `Authorization: Bearer` header.

Official documentation: [Grok Build: MCP servers](https://docs.grok.com/build/features/mcp-servers)

## Grok web

**Status:** Verified for sign-in and reads (grok.com, hosted; 2026-12-21; PROGRAM-29 seq35, and an earlier pass on 2026-12-20, PROGRAM-95 seq55). Grok web is hosted and shows no client version, so the date identifies the build. Token renewal is not yet verified.

Grok web connects through a custom MCP connector on `grok.com` with OAuth as the default path.

1. Sign in at `https://grok.com` and open **Connect apps** at the bottom left. **Expected:** the list of apps you can connect opens.
2. Scroll to the end of the list and choose **Add a custom connector**. **Expected:** the custom connector form opens.
3. Enter the name **Outeredge** and the server link `https://mcp.outeredge.sh/mcp` exactly, then add the MCP server. **Expected:** Grok starts the sign-in for the new connector.
4. Sign in to your Outeredge account in the browser and approve access. **Expected:** the Outeredge connector shows as connected.
5. Open a new conversation, enable the Outeredge connector, and run the [connection check](#check-the-connection) prompt. **Expected:** Grok lists the Outeredge tools and returns one Outeredge market-data domain from `discover_market_data`.

On Grok Business and Enterprise plans, a team admin first adds the connector in the xAI console (**Grok Business → Connectors → + Add Connector → Other**, with the server URL); members then connect their own accounts.

**Skill/plugin route:** no plugin format; the Grok web connector is the connection. In a local agent that supports skills, install the Outeredge skill with `DISABLE_TELEMETRY=1 npx skills add outeredge-sh/outeredge --skill outeredge`.

### Fallback: API key (Grok web)

Grok web custom connectors use OAuth; there is no documented API-key header path for this connector. If you need an API-key connection, use [Other MCP clients](#other-mcp-clients).

Official documentation: [Grok: Connectors](https://docs.grok.com/grok/connectors)

## Antigravity CLI

**Status:** Supported by the client, not yet verified with Outeredge.

Antigravity CLI (`agy`) replaces Gemini CLI. Google stopped serving Gemini CLI to individual users on 2026-06-18 ([Google's announcement](https://developers.googleblog.com/an-important-update-transitioning-gemini-cli-to-antigravity-cli/)). Antigravity connects to remote MCP servers over Streamable HTTP and signs in with OAuth automatically.

1. Run `agy mcp add --type http outeredge https://mcp.outeredge.sh/mcp`. **Expected:** Antigravity adds the `outeredge` server to its MCP config with `serverUrl` set to the Outeredge URL.
2. Start `agy` and run `/mcp`. **Expected:** `outeredge` is listed as `[Auth Needed]`.
3. Select `outeredge`, press Enter, choose **Authenticate**, and sign in to Outeredge in the browser. **Expected:** the server is authenticated and its tools are listed.
4. Run the [connection check](#check-the-connection) prompt. **Expected:** the response lists one Outeredge market-data domain from `discover_market_data`.

In the Antigravity app, the same server is added under **Plugins → Installed → MCP Servers → Add MCP Server (+) → + Custom**: enter the **Server URL**, click **Continue**, then **Add**, and **Authenticate** when asked.

**Skill/plugin route:** install the Outeredge skill with `DISABLE_TELEMETRY=1 npx skills add outeredge-sh/outeredge --skill outeredge` (the CLI detects your agents). If you used Gemini CLI before, `agy plugin import gemini` brings your Gemini CLI extensions over.

### Fallback: API key (Antigravity CLI)

Only if OAuth sign-in is not possible: [create a scoped API key](#create-an-api-key), set `OUTEREDGE_MCP_TOKEN` in the environment, and add the server with the header:

```sh
agy mcp add --type http -H "Authorization: Bearer $OUTEREDGE_MCP_TOKEN" outeredge https://mcp.outeredge.sh/mcp
```

Alternatively, merge [the Antigravity example](https://github.com/outeredge-sh/outeredge/blob/main/examples/mcp/antigravity.json) into Antigravity's MCP config.

[//]: # (Plugin route left out on purpose: agy plugin install with a GitHub URL is untested with this repository's layout. Try it after the beta. PROGRAM-112 ruling.)

Official documentation: [Google Antigravity: MCP](https://antigravity.google/docs/mcp)

## OpenCode

**Status:** Verified (OpenCode CLI 1.19.6, MCP only; 2026-12-20; operator report, PROGRAM-95 seq55): OAuth sign-in, reads, and token renewal in a new process.

1. Run `opencode mcp add outeredge --global --url https://mcp.outeredge.sh/mcp`. **Expected:** OpenCode writes the remote Outeredge server to its global configuration.
2. Run `opencode mcp list`. **Expected:** `outeredge` appears in the list; remote servers use OAuth by default, so it may show `needs authentication`.
3. Run `opencode mcp auth outeredge` (or open OpenCode, run `/mcps`, select **outeredge**, and sign in) and complete the Outeredge sign-in in the browser. **Expected:** the list shows `outeredge` as connected.
4. Run the [connection check](#check-the-connection) prompt in OpenCode. **Expected:** the response lists one Outeredge market-data domain from `discover_market_data`.

**Skill/plugin route:** no Outeredge plugin for OpenCode; install the Outeredge skill with `DISABLE_TELEMETRY=1 npx skills add outeredge-sh/outeredge --skill outeredge`.

### Fallback: API key (OpenCode)

Only if OAuth sign-in is not possible: [create a scoped API key](#create-an-api-key), set `OUTEREDGE_MCP_TOKEN` in the environment, and add the server with an explicit header and `oauth: false` in `opencode.jsonc`:

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "outeredge": {
        "type": "remote",
        "url": "https://mcp.outeredge.sh/mcp",
        "oauth": false,
        "headers": {
          "Authorization": "Bearer {env:OUTEREDGE_MCP_TOKEN}"
        }
      }
    }
  }
}
```

Official documentation: [OpenCode: MCP servers](https://opencode.ai/docs/mcp-servers/)

## OpenClaw

**Status:** Supported by the client, not yet verified with Outeredge.

1. Install the plugin: run `openclaw plugins install outeredge --marketplace outeredge-sh/outeredge`. **Expected:** OpenClaw installs the `outeredge` plugin and its MCP server.
2. Sign in with OAuth: run `openclaw mcp login outeredge` and follow the printed authorization URL. With a running Gateway, approve in the browser and return to the terminal. **Expected:** the Gateway saves the Outeredge OAuth credentials and `openclaw mcp status --verbose` shows the server's authorization state.
3. Check the server: run `openclaw mcp doctor outeredge --probe`. **Expected:** the doctor connects, lists the Outeredge tools, and reports no errors.
4. Run the [connection check](#check-the-connection) prompt in a direct chat. **Expected:** the response lists one Outeredge market-data domain from `discover_market_data`.
5. To update, stop the Gateway, run `openclaw plugins update outeredge`, then start the Gateway again. **Expected:** the latest Outeredge plugin loads at the next start.

**Skill/plugin route:** plugin install (step 1: `openclaw plugins install outeredge --marketplace outeredge-sh/outeredge`); the plugin bundles the Outeredge skill, so no separate skill install is needed.

### Fallback: API key (OpenClaw)

Only if OAuth sign-in is not possible: [create a scoped API key](#create-an-api-key), set `OUTEREDGE_MCP_TOKEN` in the Gateway environment, and merge [the OpenClaw example](https://github.com/outeredge-sh/outeredge/blob/main/examples/mcp/openclaw.json) into your OpenClaw configuration under `mcp.servers.outeredge`; the example sends the key as an `Authorization: Bearer` header.

Official documentation: [OpenClaw: MCP](https://docs.openclaw.ai/tools/mcp)

## Pi

**Status:** Supported by the client, not yet verified with Outeredge (API-key connection passed a live check 2026-12-19, PROGRAM-29 seq9 row 10; OAuth path not yet tested).

1. Run `pi mcp add outeredge --url https://mcp.outeredge.sh/mcp`. **Expected:** Pi writes the remote Outeredge server to `~/.pi/agent/mcp.json`; add `-l` to write `.pi/mcp.json` in the current project instead.
2. Sign in with OAuth: run `pi mcp login outeredge` (or inside an interactive Pi session run `/mcp login outeredge`), then approve the Outeredge sign-in in the browser. **Expected:** Pi stores the OAuth credentials and the server shows as connected.
3. Run `pi mcp list`. **Expected:** `outeredge` is listed with its tools and no errors.
4. Run the [connection check](#check-the-connection) prompt in a Pi session. **Expected:** the response lists one Outeredge market-data domain from `discover_market_data`.

**Skill/plugin route:** no plugin format; install the Outeredge skill with `DISABLE_TELEMETRY=1 npx skills add outeredge-sh/outeredge --skill outeredge`.

### Fallback: API key (Pi)

Only if OAuth sign-in is not possible: [create a scoped API key](#create-an-api-key), set `OUTEREDGE_MCP_TOKEN` in the environment, and run `pi mcp add outeredge --url https://mcp.outeredge.sh/mcp --bearer-token-env-var OUTEREDGE_MCP_TOKEN`, then `pi mcp list`. This is the API-key path that passed a live check on 2026-12-19 (PROGRAM-29 seq9 row 10).

Official documentation: [Pi: MCP servers](https://docs.earendil.com/pi/latest/mcp)

## Other MCP clients

**Status:** Depends on the client.

Use **remote Streamable HTTP** with the URL only, and sign in with OAuth when the client asks. A client that supports MCP authorization discovers the sign-in from the server and registers itself (DCR is on).

1. Add the server as a **remote Streamable HTTP** MCP server with URL `https://mcp.outeredge.sh/mcp` and no authentication header. For clients that use the `.mcp.json` format:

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

   **Expected:** the client lists `outeredge` as a configured remote MCP server.
2. Start the OAuth sign-in when the client asks (or run the client's MCP sign-in command), and approve the Outeredge sign-in in the browser. **Expected:** the client stores the OAuth token and shows `outeredge` as connected.
3. Run the [connection check](#check-the-connection) prompt. **Expected:** the response lists one Outeredge market-data domain from `discover_market_data`.

**Skill/plugin route:** no plugin format; install the Outeredge skill with `DISABLE_TELEMETRY=1 npx skills add outeredge-sh/outeredge --skill outeredge`.

**Goose:** this route works in Goose 1.64 (standalone): OAuth sign-in with dynamic client registration, reads, and token renewal in a new process after the token expired (2026-12-20, operator report, PROGRAM-95 seq55).

### Add the skill

The Outeredge skill helps your agent choose the right Outeredge tools. It is optional and grants no data access. For an agent without an Outeredge plugin, install it from this repository with the [skills CLI](https://skills.sh/docs/cli) (needs Node.js):

```sh
DISABLE_TELEMETRY=1 npx skills add outeredge-sh/outeredge --skill outeredge -g
```

`-g` installs it for your user in every project; leave it out to install it in the current project only. The CLI finds your agents, or name one with `-a`, for example `-a claude-code`. Updates are not automatic: run `DISABLE_TELEMETRY=1 npx skills update` to get the latest version. `DISABLE_TELEMETRY=1` stops the CLI from reporting the install to skills.sh.

### Fallback: API key (Other MCP clients)

**Fallback for clients that cannot sign in with OAuth:** send a scoped API key as an **Authorization: Bearer** header. Start from the snippet below or the [client-specific config examples](https://github.com/outeredge-sh/outeredge/tree/main/examples/mcp).

#### Create an API key

1. Open [API keys in your Outeredge account](https://accounts.outeredge.sh/account/api-keys). In **Products and API keys**, open **API keys** and select **Create key**. **Expected:** the API key creation form opens.
2. Select only the products this client needs and choose an expiry. **Expected:** the form shows the selected scopes and expiry; a key cannot grant access beyond your account's entitlements.
3. Copy the personal access token (PAT) when it appears; it is shown only once. **Expected:** the PAT is copied for storage in your client's secret store or a supported environment variable; never commit a key to your config.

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

The filename, transport key, and variable syntax vary. For Pi, for example, use the installed client's MCP configuration and check the connection in `/mcp`. Consult your client's documentation before copying a template.

Official documentation: [Model Context Protocol: Connect to remote servers](https://modelcontextprotocol.io/docs/develop/connect-remote-servers)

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

Check that the client used an Outeredge tool. If the server connects but the tool is missing, verify that the signed-in account (or the fallback key) includes Market Data. For more help, see [troubleshooting](https://docs.outeredge.sh/docs/platform-troubleshooting). For beta help, open an issue on [this repository](https://github.com/outeredge-sh/outeredge/issues) or ask in the Discord beta `#problems-and-tips` channel (use `/issue` there to file it).

<!-- END: OUTEREDGE-CONNECTION-GUIDE -->

## About this repository

- [Plugins and workflow skill source](plugins/outeredge/): manifests and the provisional skill shared by Claude Code and Codex.
- [Client config examples](examples/mcp/): OAuth examples (URL-only, and Claude Code with the registered client) first, then API-key fallback templates for Antigravity, Grok Build, Hermes Agent, OpenClaw and VS Code.
- [Connection guide source](docs/connect-a-client.md): the shared Markdown for this README and the public documentation. Run `python3 scripts/sync-connection-guide.py` after editing it.
- [Release process](RELEASING.md) · [Changelog](CHANGELOG.md) · [Report a bug](https://github.com/outeredge-sh/outeredge/issues/new)
