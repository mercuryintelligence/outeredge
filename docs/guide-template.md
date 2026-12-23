# Client guide template

Every harness section in [Connect a client](connect-a-client.md) follows this template. The structure check in `scripts/build-packages.py` enforces it, and `scripts/build-packages.test.py` covers the failure cases.

## Section shape

````markdown
## Harness name

**Status:** <Verified (version, date) | Supported by the client; OAuth sign-in with Outeredge not yet verified | Depends on the client>

<One or two sentences: what connects, and that OAuth is the default path.>

1. <Exact action>. **Expected:** <observable result>.
2. <Exact action>. **Expected:** <observable result>.
3. <Exact action>. **Expected:** <observable result>.

**Skill/plugin route:** <plugin install command for a harness with a plugin format, or the skills.sh one-liner for a harness without one>.

### Fallback: API key (<Harness>)

<Only when OAuth cannot be used: create a scoped key and send it as an Authorization: Bearer header.>

Official documentation: [<Official vendor MCP configuration page>](<url>)
````

## Rules the checker enforces

- One `##` section per supported harness, exactly once, with the GitHub anchor recorded in `docs/harnesses.json` (`anchor`).
- The first line after the heading is a `**Status:**` line.
- Every numbered step in a harness section states the exact action and includes `**Expected:**` with the result the reader should see.
- OAuth is the default path, with at least three numbered steps before any fallback.
- Where a plugin is the main route, a `### Fallback: connector without the plugin (<Harness>)` section may follow the OAuth steps; it uses OAuth too. Any API-key route appears only under a `### Fallback: API key (<Harness>)` heading placed after the OAuth steps. No `Authorization: Bearer` header, `bearer_token_env_var`, or `--bearer-token-env-var` appears before that heading. Every heading slug in the guide must be unique (Platform mirrors the guide and its renderer rejects duplicate slugs), so repeated headings such as the fallback heading always name their harness.
- Each section states its skill/plugin route: plugin install for a harness with a plugin format, or the skills.sh one-liner `DISABLE_TELEMETRY=1 npx skills add outeredge-sh/outeredge --skill outeredge` for a harness without one.
- The section's final line is `Official documentation: [label](url)`, and `url` matches the row's `official_link` in `docs/harnesses.json`.
- No `3.0` version mention appears in the guide; the plugin line is 1.x.
- Commands use placeholders or environment variables only; no secret or test key is written into the guide.
- The guide contains no HTML comments (`<!--`); use Markdown comments (`[//]: # (...)`) where a comment is needed.
