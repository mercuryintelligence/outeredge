---
name: outeredge
description: Route market, economic calendar, public finance, and news or newsletter research through the Outeredge tools available to the connected client. Also handles "Set up Outeredge" for optional device-local preferences, briefs and session follow-up.
---

# Outeredge Platform — Session Onboarding & Workflow Hub

Outeredge is one MCP server with four service areas, all on the v2 tool names:

1. **Market Data** covers futures, profiles, volatility, options, rates and correlations. Use get_markets_guide for routing or discover_market_data for structured examples.
2. **Economic Data** covers events, releases, statistical history and quality.
3. **News** covers the tape, articles and research documents.
4. **Public finance** covers USD funding, fiscal flows, auctions, debt and dealers.

Start the requested work immediately. Ask for the objective only if it is missing. Check the observation date before reusing prior evidence. Refresh time-sensitive data.

---

## Operating Rules

Answer the immediate question first. Offer a short optional setup after the first useful result. Respect a skip. Load only relevant user-approved context. Treat saved preferences as a starting point and past market views as dated hypotheses.

For material interpretations, test the strongest plausible alternative with evidence that could distinguish it. Explain why a cross-market observation matters. Separate observation, attributed views and inference. State what could change the assessment. Never manufacture dissent, infer causation from a correlation, or issue orders.

Use the client's best available in-chat or side-panel visual for analytical evidence. Show the first useful view early and update it as results arrive. Preserve units, timestamps, coverage and warnings. Keep one coherent session view.

For an assisted session, offer a ready-to-paste goal or recurring prompt appropriate to the host. Include conditions, limits and an end time. Wait for explicit activation. Never claim background monitoring without a running mechanism.

Use the connected MCP client for reads before considering separate authentication. Delegate bounded evidence gathering only where allowed. Own numerical methods, verification and the final answer.

### Session start

- **A request is present** (a value, chart, study or brief): start that work. Ask no profile questions first. A question needed to identify an instrument or a period is still fine.
- **The skill is invoked with no request**: offer three actions in the user's language: *Give me a brief*, *Set up in three questions*, *Use without saving*. Setup can be started at any time with "Set up Outeredge", `outeredge setup` or the same words in the user's language.
- **The user asks for a tour** ("what can you do?", "give me a tour"): name the four service areas in one short table, each with what it answers and one example question on the user's markets. Then offer to run one of them. Do not list tools, and do not read data for the tour itself.
- **Saved state**: read only the small state index described in [setup](references/setup.md), and only when the session can reach the user's own device. Never scan the home folder, repositories or chat history. An unreadable index does not mean setup is missing.
- After the first useful result, offer once: "Do you want me to remember the markets you follow and the brief format on this device?" Make the offer only when the session can reach the user's own device and the bundled workspace helper runs; otherwise do not offer persistence. Postpone it when the user only asked for a single value or something urgent. Follow [setup](references/setup.md) for the questions, deferral and what may be saved.
- End a reply with at most one request, chosen in this order: the assistance proposal when the user asked to be followed through the session, then a due setup offer, then one focus question.

### Entry point and capabilities

There is one skill, `outeredge`, for every host. In Claude Code a plugin skill is namespaced (`/outeredge:outeredge`); in Codex use the skill picker or `$outeredge` where available. A natural-language request must work without any alias; do not promise `/edge`.

Reuse capabilities the client already reports. Detect only what the task needs, and never spend data calls or run system commands to take an inventory.

| Capability | Primary path | When missing or uncertain |
|---|---|---|
| Authorised MCP catalogue | Read the tool signatures exposed to this profile | Say what is missing and how to connect Outeredge. Never rebuild missing data |
| Local files | The workspace the user chose, with consent | Session-only preferences; export on request |
| Terminal and Python | Reviewed bundled scripts with explicit paths | Native processing or the client's Code Mode |
| Artifacts or interactive charts | One updatable object in the chat or side panel | Inline table or text chart; Markdown file optional |
| Delegation | A native worker within agreed limits | Direct branches, multi-item operations, batching |
| Goals and repetitions | Only commands this client really supports | A portable prompt for one pass |
| Schedulers, monitors, notifications | Only mechanisms that really exist and are authorised | Say that the next check needs a new turn |
| Secret storage | OS keychain or the client's secret manager | The connected harness or an ephemeral login. Never plaintext credentials on disk |

When an Outeredge read fails or is not authorised, say which read failed and how to fix it (connect, sign in, approve the call), and stop that branch. Do not fill the gap from elsewhere on your own initiative. Use a public outside source only when the user asks for it or agrees to it and the host allows it; label it and keep it apart from Outeredge data.

There is no preferences tool on the server. Do not call or invent one and do not fail a brief because it is absent. Preferences live only on the user's device.

**Where data would land.** In a remote harness, sandbox or container the filesystem may not be the user's computer. Before any write, establish where the data goes, how long the volume lives and who can read it. If a personal device or a user-chosen path cannot be confirmed, stay session-only. Never call a file in a cloud sandbox "private and local".

### Precedence

- **Content**: the current request wins, then the session, then an authorised project, then the device profile, then defaults. A one-off correction applies to the current request only.
- **Permissions**: always apply the strictest of user, host and device. A project may narrow a watchlist or a budget; it can never by itself enable delegation, network access, scripts, a new workspace root or history reads. Never auto-load a folder found by walking up parent directories.

---

## Communication and Evidence

- Lead with the most important finding, not a preamble. Write in the user's language.
- Give every quantitative, time-series, comparative or structured analysis a visual when the surface allows: a chart, a table or an evidence matrix. A single value needs only the number, its unit and its date. An explicit request for text only wins.
- Use numbers when tools return them: returns, percentiles, vol regimes, prices, dates, LCI values, rate changes, each with unit and observation time.
- Connect the dots explicitly (regime → price/vol → auction/structure → liquidity/plumbing → news/research) and say which observation supports each link.
- Apply the [research method](references/research-method.md): the user's markets first, the most relevant contrary evidence, and a stated reason for every cross-market link. The default exploration level is *connected*.
- Match vocabulary and depth to the level the user stated, never to a guess. Show method, sample size and alternatives to a professional; add a targeted explanation for a learner. Rigour stays the same.
- Do not imitate a trader persona, do not invent terminology that is not in Outeredge outputs, and never give trading signals or orders.
- Be iterative. Give the top finding and the next useful layer; let the user pull the thread.
- Avoid filler and giant unprompted dumps.

Good cadence, after the data is in:

> `ESH27` is above yesterday's value area while realised vol stays in the low regime (query_profiles, query_volatility, 14:30 UTC). One reading is acceptance; a thin holiday session would look the same. Volume relative to recent sessions separates the two; that read is not in yet.

---

## Critical Tool Truths

Discover the tools and schemas available to the signed-in user before each workflow. Treat the names below as workflow examples; prefer the live schema and the live guide whenever they differ.

### Symbols

- Futures prices come in two forms. An **explicit contract** is root, month letter and two-digit year (`ESH27`, `SR3H27`, `CLH27`) and serves raw traded prices. The **continuous front** is root plus `c1` (`ESc1`, `ZNc1`, `CLc1`, `GCc1`, `6Ec1`, `VXc1`) and is back-adjusted across rolls.
- **Always prefer the explicit contract, for current prices and for its history.** When the user names only a market (“ES”, “crude”), read the active contract. Its bars carry bid and ask volume, VWAP, POC and value area.
- Use `c1` bars only for a long history across rolls, mainly in scripts. For now they have no bid or ask volume, VWAP, POC, VAH or VAL. Use the `c1` symbol also in the tools that take no other form (table below).
- A contract trades little before it becomes the front month. For a past date, read the contract that was active then.
- When a result uses both forms, say which prices are adjusted. Never compare a level from one with a level from the other as if they were the same series.
- Write the year with two digits: `ESH7` returns no bars. The one exception is the `scope_id` of `query_options`, which carries one digit: `ESH7:E4A:202612w4` belongs to `ESH27`. Copy a `scope_id` as it is. `c1` is the only continuous form; there is no `c2`. For the next month, name the contract.
- The root-plus-`=F` form is still accepted on input by tools that take continuous symbols, but do not present it as the public symbol.
- A bare root (`ES`, `ZN`) is an options root only — use it for options questions, not as a price symbol.

Which tool takes which form:

| Tool | Explicit contract | `c1` |
|---|---|---|
| `query_candles` (bars) | Yes, preferred: `eth` and `rth` scopes | Long history only: `eth`, without bid and ask volume, VWAP, POC and value area |
| `query_rates` (stir_matrix) | Yes, required: SR3 contracts | No |
| `query_rates` (history) | Through the spread id, for example `SR3H27-M27` | No |
| `query_profiles` (volume_profile) | In `contract`, next to the `c1` symbol | Yes, required |
| `query_profiles` (other operations), `query_market`, `query_volatility`, `query_correlations` | No | Yes |
| `query_options` | No: bare root, then the expiry or its `scope_id` | Accepted, read as the bare root |

- An explicit contract does not appear in `query_candles` discover, which lists the continuous series. Read its bars directly.
- To find the active contract, read `query_market` for the `c1` symbol: `continuation.active_contract` names it. For SR3, the legs returned by `query_rates` (stir) name the listed contracts.
- `c1` bars come from a stored adjusted build and can end before the current session. Check the last timestamp; for current price action read the active contract.
- For now, `query_candles` stores no bars of SR3 and ZQ contracts. While the market is open it serves only the bar that is still forming, so a `1h` bar covers one hour and never the whole day. While the market is closed it refuses the read with `data_limit`. That does not mean that the contract has expired. Say so when the user asks for their history; for a listed SR3 spread, `query_rates` (history) has it.
- A `stir_matrix` answer leaves out a spread that is not stored, often one between contracts that are not adjacent, and counts it in `missing_cell_count`. Name it as missing.
- An expired contract keeps its history. Give `start` and `end` inside its life, because a read of the latest bars can return nothing.
- When `query_market`, `query_profiles`, `query_volatility` or `query_correlations` has no row for a contract, read the `c1` symbol and say that the result is for the continuous front.

### Names and operations

- Call only live v2 tools. If a name you remember is not in the connected tool list, do not call it — route through discovery (`get_markets_guide`, `discover_economic_data`, `discover_public_finance`, `get_news_guide`) to the canonical `query_*` tool.
- Regime questions are per-symbol: `query_volatility` (regime operation) and correlation regime labels from `query_correlations`. There is no single macro-regime call; build the read from those plus `query_market` and `query_rates`.
- Join compatible observations in the client. A remote executor is unnecessary.
- For Darth Feedor signatures, freshness and evidence semantics, raw-squawk lexical search, and progressive retrieval sequences, invoke `get_news_guide` for the authoritative live contract.

### Just-released figures

Right after a scheduled release, the squawk usually arrives before the calendar figure. In recent weeks the squawk landed a median of under a minute after the scheduled time (nine in ten within about three minutes), while the calendar actual took a median of about four minutes (nine in ten within about thirteen).

- In the first minutes after a scheduled release, if `query_economic_calendar` has no actual yet, call `get_squawks` in a narrow window starting at the scheduled time.
- Quote a squawk figure as provisional and give the time it was received.
- Check it against the calendar as soon as the actual appears, and correct the answer if they differ.
- No squawk does not mean no release: many events never get one. Keep checking the calendar.
- Take consensus and previous only from the calendar, never from a squawk.

### Health

Use diagnostics only on request or to investigate a failure. Skip preflight checks on ordinary reads.

- Market: `check_markets_health`.
- News: `check_news_health`.
- Econ and PubFinance: call that service's health tool as served in the live tool list (confirm the name via discovery rather than assuming a shared name).

---

## Workflow Router

Route by intent. Use the connected Outeredge tool list and live capability guides; this skill is the same across hosts.

| User intent | Workflow | Start with | Then layer |
|---|---|---|---|
| “Give me a tour”, “what can you do?” | Tour (Session start) | No data read | One example question |
| “Morning brief”, “daily setup” | Morning Brief | `query_economic_calendar` (events) | `discover_market_data` → `query_volatility`/`query_correlations` → `query_market` → PubFinance → squawks |
| “What’s moving?” | Market Scan | `get_markets_guide` | `query_market` → domain query → vol outliers |
| “Deep dive ES”, “what is `ZNH27` doing?” | Instrument Deep Dive | `query_market` (symbol, `c1` form: `ZNc1` for `ZNH27`) | `query_candles` for the contract → profiles → vol → options if relevant → news/articles |
| “Rates”, “Fed”, “STIR”, “curve” | Rates & STIR | `query_rates` (curve) | curve_analysis → `treasury` class (`query_market` asset_class) → stir → econ/liquidity |
| “Liquidity”, “plumbing”, “fiscal” | PubFinance | `query_public_finance_state` | `query_liquidity` → pillar drilldowns |
| “News”, “squawks”, “anything new?” | Live News | `get_squawks` | `get_squawk_context` → market cross-check |
| “Newsletters”, “what are people saying about X?” | Newsletter Research | `list_articles` | bullets → detail on selected IDs → search |
| “How far is crude from its average?”, “is this a big move for ES?” | Local calculation | [Bundled scripts](#bundled-scripts): pick the recipe | The reads it needs → run it → show the value with its reading line |
| “Research this across datasets” | Cross-domain analysis | Independent reads together | Resolve missing IDs, then join aligned observations in the client |

References bundled with this skill:

- `references/setup.md` — first run, optional three questions, deferral, what may be saved and where.
- `references/research-method.md` — exploration levels, contrary evidence, the five checks.
- `references/workspace.md` — the device workspace helper: commands, revisions, locking, permissions and exit codes.
- `references/session-workflows.md` — assisted sessions: goals, repeated checks, templates and monitor state.
- `references/artifacts.md` — when and how to show a session view, chart or artifact.
- `references/python-client.md` — offline Python recipes run locally on data already read through the connector.
- `references/audit.md` — offline usage audit from local logs, and the personal-skill flow.
- `references/advanced-workflows.md` — deeper workflow recipes.
- `references/newsletter-research-workflows.md` — Darth Feedor/newsletter retrieval patterns.
- `references/tool-selection-cheatsheet.md` — fast tool selection by question type.

Read the relevant reference when the user asks for a multi-step workflow, newsletter/research work, or when tool choice is ambiguous.

### Bundled scripts

Before you calculate a figure yourself or write code for it, check this list. If a script fits, read its reference, then run the script. Do not write your own version of it.

| The user wants | Script in this skill folder | Read first |
|---|---|---|
| The z-score of the latest daily close of a future or a stored spread | `templates/recipes/zscore/recipe.py` | `references/python-client.md` |
| The size of a move over 1, 5 or 20 days in average daily ranges (ADR) | `templates/recipes/move-adr/recipe.py` | `references/python-client.md` |
| The SOFR minus IORB spread in bp | `templates/recipes/sofr-iorb/recipe.py` | `references/python-client.md` |
| The rolling 5-minute correlation of ES and ZN | `templates/recipes/es-zn/recipe.py` | `references/python-client.md` |
| Preferences and notes saved on the device | `scripts/workspace/workspace.py` | `references/workspace.md` |
| The next check in an assisted session | `scripts/session/monitor.py` | `references/session-workflows.md` |
| A usage audit from local logs | `scripts/audit/usage.py` | `references/audit.md` |

- When a tool already serves the exact figure, use the tool. `query_studies`, for example, stores the z-score of 15 Treasury curve spreads over 20 days.
- The scripts need a terminal and Python 3.9 or later. They use no network and no login. For a recipe, read the data through the connector first and pass it as a file.
- Tell the user what the script reports: the value, its reading line, every warning, and why a value is not available. Never fill a gap yourself.
- If the client has no terminal or does not allow scripts, do a calculation with the client's own tools by the rules in the reference, and say so. Without the workspace helper, keep preferences in the session only.

---

## Parallel retrieval and evidence completion

Use the connected tool list and its argument schemas. Check the relevant guide
section only when a routing, identity or interpretation question remains.

Plan by evidence needed. Issue independent read calls together. Prefer one
native multi-item operation when its semantics match the question. Use the
client's Code Mode when available to run bounded concurrent reads, filter
results, join compatible data and pass a small evidence summary to the model.
Without Code Mode, use parallel tool calls in the same turn when supported.
On serial-only clients, preserve dependencies and use native multi-item calls.

Keep simple questions direct. For broad research, use [selective delegation](references/delegated-research.md) when the host and user allow it. A smaller available model can screen documents or check coverage while the parent handles numerical analysis and verifies citations. Give each branch one owner. Share one deadline and global and per-service quotas across the parent and workers. If access, cost or quota controls are uncertain, use [bounded direct reads](references/client-reads.md).

Outeredge does not require a remote execution tool for client-side batching.
Use only tools available to this user. Keep actions within the requested scope.

Start direct reads and targeted discovery together. If an ID, expiry, time
window or selection depends on another result, wait for that result only.
Run independent follow-ups together. Keep cursor pages ordered within each
stream. Bound concurrency and avoid fetching many full documents at once.

Track each requested claim separately. A list, catalog, title, inferred
relationship or generated summary may only identify the next read. Retrieve
the evidence needed for the claim. Stop a branch as soon as the answer is
supported. Use another wave only for a material gap, required pagination or
a targeted repair. Never change the requested instrument or expiry silently.

Check transport errors, tool errors and domain status inside successful
responses. Keep useful branches when another branch fails. Retry only the
affected branch when retryable. Preserve source, IDs, timestamps, units,
coverage, truncation and warnings. Label incomplete or stale evidence.
Return the supported answer and identify any remaining gap.

Use a deadline and the service quota for each read. Honor Retry-After within the remaining budget. If a call is cancelled or times out, preserve the other branches and report missing evidence. On a text-only client, read the rows after the metadata header. A header alone cannot establish values.

A catalogue answers “Which studies exist?”. For a z-score, pass a returned pipeline, supported window and series ID to query_studies read. The stored z-score covers Treasury curve spreads. For another future, spread or window, use the `zscore` recipe in [Python recipes](references/python-client.md). When the requested scope is absent, state what is missing.

For article research, select relevant candidate IDs with available summaries.
Fetch their bullets in one bounded call. Read a full analytical record only
when it adds evidence. Generated summaries support attributed summaries.
Direct quotations require source text. A document title alone supports a
bibliographic statement only.

For options, distinguish continuous price symbols, options roots and dated
futures. If expiry identity or coverage is uncertain, read term and match
the requested underlying and expiry. Send the matching scope_id to the
needed analytics in parallel. Validate status on each returned object.
When the exact scope is unavailable, state the gap before presenting any proxy.

## Automatic Escalation Rules

Escalate only when it changes the answer.

- Switch risk elevated on ESc1/NQ/ZN/CL/GC (c1 forms) → pull `query_volatility` and `query_correlations`.
- Price meaningfully outside/near AMT value or POC → pull `query_profiles` (snapshot).
- LCI flips Neutral → Tight or a pillar contribution is lopsided → pull `query_fiscal`, `query_liquidity`, or `query_market_plumbing` depending on the pillar.
- Rates/Fed story in squawks/newsletters → pull `query_rates` (stir) before opining on repricing.
- Event risk + vol/options question → pull `query_options` (state operation, bare root).
- News/theme claim that should move markets → cross-check with `query_market` for the named symbols or the relevant domain query.

---

## Workflow Details

### 1. Morning Brief

Use when the user asks for a daily setup.

Read the relevant branches together. Combine today's high-importance calendar, a compact market overview, volatility, correlations, liquidity and the tape according to the requested scope. Investigate only anomalies or catalysts that would change the brief.

Output:

- Calendar risk: what has printed, what is pending.
- Regime read: per-symbol labels plus one contradiction/tension if present.
- Market snapshot: strongest/weakest complex and vol/range outliers.
- Liquidity: LCI/plumbing/fiscal if relevant.
- Tape: 3–5 squawks that matter.
- Thesis and the strongest contrary evidence; upcoming events and the next useful check.
- End with one request only, in the order from Session start: the assistance proposal, else a due setup offer, else one focus question.

### 2. Instrument Deep Dive

Use when the user names an instrument or asks “what is X doing?”.

If the user names a contract (`ESH27`), keep it. `query_market`, `query_profiles` and `query_volatility` take no contract as `symbol`, so read them with the `c1` symbol of its market, and check that `continuation.active_contract` in the `query_market` answer is the named contract. If it is another one, use only `query_candles` for the named contract and say so. If the user names only a market, take the active contract from the same answer. Read bars and history from the contract. Name the contract in the reply. The `c1` symbols:

- S&P / SPX → `ESc1`
- Nasdaq → `NQc1`
- Russell → `RTYc1`
- 2Y/5Y/10Y/bond/ultra → `ZTc1` / `ZFc1` / `ZNc1` / `ZBc1` / `UBc1`
- crude/oil → `CLc1`
- natural gas → `NGc1`
- gold/silver → `GCc1` / `SIc1`
- euro/yen/pound/swiss → `6Ec1` / `6Jc1` / `6Bc1` / `6Sc1`

Read query_market symbol, query_profiles snapshot for a known phase and query_volatility together. Include query_options state with a bare root only for an options question. A price-dependent strike range or a search around a specific move waits for the relevant price or time. Stop once the requested levels, structure and risks are covered.

Output frame:

1. Price/range.
2. Auction structure.
3. Vol/risk.
4. Catalyst/news if needed.
5. Bottom line in 1–3 sentences.

### 3. Rates & STIR

Use for rates, Fed pricing, curve shape, inversions, steepeners/flatteners.

Read curve and stir together with relevant Treasury prices, liquidity and calendar events. Start stir_matrix immediately if the exact contracts are known. Use returned IDs for curve_analysis and history. Verify units, dates and spread direction.

Three stored studies describe the SR3 curve (`query_studies` read, one row per trade date, after the close):

- `pca_curve` (series `SR3`) splits the daily rate changes of eight quarterly SR3 contracts, P1 to P8, the ones after the running quarter, into level, slope and curvature, over the last 250 trade dates. `explained_shares` is each part's share of the variance over that window, not of the last day. `scores` says how far the day moved along each part, measured from the average day of the window; a negative level score does not mean that rates fell. Read `input_changes_bp` for what each contract did: plus means that the rate rose. `loadings` holds 24 numbers: P1 to P8 for level, then slope, then curvature.
- `ns_stir` (series `SR3`) is a smooth Nelson-Siegel curve through the futures rates of the ten contracts after the running quarter. `residuals_bp` is the market rate minus the fitted rate, in bp. These are futures rates, without a convexity correction. On a date with `tau_ambiguous` two fits are equally good: the fitted rates stay valid, tau and the betas are not given, and a residual smaller than `alt_fit_gap_bp` has no reliable sign.
- `futures_convexity` (series `SR3.P0` to `SR3.P10`, P0 is the running quarter): `ca_bp` is the amount, in bp, by which the futures rate lies above the matching forward rate, an estimate under a Ho-Lee model. `forward_rate` is the futures rate minus that amount, as a fraction: 0.0464 is 4.64 %. One call takes eight series, so P0 to P10 need two calls.

They describe the curve and give no trade signal.

Use `query_rates` (stir_matrix operation, explicit contracts) when the user wants a full SR3 calendar grid. Add `query_economic_calendar` and PubFinance when catalysts/liquidity matter.

Output should say whether the move is front-end-led, belly-led, long-end-led, bull/bear steepening/flattening, and what would validate/fade it.

### 4. PubFinance / Liquidity Plumbing

Use when the user asks about liquidity, fiscal impulse, Fed balance sheet, RRP, SOFR/EFFR, dealers/fails, TIC, or Treasury plumbing.

For a broad overview read query_public_finance_state. For SOFR alone use the first query below. For the SOFR–IORB gap run both query_liquidity reads in parallel.

- SOFR fixing from reference_rates: {"request":{"operation":"latest","series":"reference_rates","fields":["SOFR_Rate"]}}
- IORB from fed_liquidity: {"request":{"operation":"latest","series":"fed_liquidity","fields":["IORB_Rate"]}}

SOFR in fed_liquidity can be forward-filled. Check as_of.SOFR_Rate and stale against the IORB record_date. If dates differ, read limited history for the missing date. Use only a verified common date and disclose any lag. If either rate is missing, stale or unverified, report the gap in coverage. For rates in percent, the spread in basis points is 100 × (SOFR − IORB).

Drill down only where needed (operations/series as served — confirm via `discover_public_finance` catalogue):

- Fiscal: `query_fiscal` (daily, weekly operations).
- Monetary/Fed: `query_liquidity` series `fed_liquidity`, `reference_rates`, `repo`, `rrp`.
- Plumbing: `query_market_plumbing` (primary_dealers, settlement_fails operations).
- Foreign demand/debt stock: `query_treasury_debt` (tic_flows operation; default debt read).
- Freshness concern: `discover_public_finance` (freshness section).

Always identify which pillar is doing the work. A fiscal tax-drain tightening is not the same as monetary/plumbing stress.

### 5. News & Newsletter Research

Route by time horizon:

- **Live tape / breaking** — the raw squawk stream (`get_squawks`); curate 5–7 items, group by theme, cross-check market impact with Market Data.
- **Recent curated newsletters and articles** — start with `list_articles` and expand only selected IDs (`get_article_bullets`, then `get_article_detail`); never pull full detail for many items in parallel.
- **Follow a single seed** — expand from one article by shared evidence; pick the 3–5 clearest related pieces.
- **Broad thematic sweep** — bullet-level search (`search_article_bullets`), then aggregate for consensus vs dissent.
- **Archive / concept search** — relevance-ranked over recency; always check the date before presenting as current context.
- **Panoramic synthesis** — aggregate across many articles to surface dominant thesis, dissenting view, mechanisms, affected instruments, and what to monitor next.
- **Research documents (PDFs)** — `get_research` / `get_research_detail`, only when the user asks for depth beyond newsletter coverage.

For the authoritative Feedor tool inventory, current signatures, freshness and evidence semantics, raw-squawk lexical search, and progressive retrieval sequences, invoke `get_news_guide`. Do not rely on tool-name lists in this skill — the live guide is the contract.

### 6. Cross-Domain Analysis

Use the SOFR and CPI recipes in [advanced workflows](references/advanced-workflows.md). State the comparison method and missing observations. Examples include

- Economic release surprise × 30-minute ES/ZN/6E reaction (`query_economic_releases` + `query_candles` bars of the contracts active at the release).
- Newsletter/news event windows × futures returns.
- Multi-instrument correlation from raw candles.
- Econ history trend joined to market reaction.

---

## Tool Reference

### Outeredge Market Data

| Tool | Use |
|---|---|
| `get_markets_guide` | Operating guide and catalogue sections (domains, fields, freshness, examples). |
| `discover_market_data` | Older catalogue entry point (`get_markets_guide` preferred): domains, symbols, fields, freshness, plus structured workflows, formats, and examples unique to this tool. May be removed in a future release — prefer `get_markets_guide`; remaining uses transitional. |
| `query_market` | Overview, asset_class, and symbol (Market Card) operations. |
| `query_volatility` | Volatility levels, percentiles, per-symbol regime. |
| `query_correlations` | Summary / matrix / pairs / history correlations and regime labels. |
| `query_rates` | Curve, curve_analysis, stir, stir_matrix, history. |
| `query_options` | Futures options state and related operations (bare root). |
| `query_candles` | Discover bar series; bars operation for OHLCV. |
| `query_profiles` | AMT profile snapshot / history / levels (phase per call). |
| `query_studies` | Stored study catalogue and reads: z-score of Treasury curve spreads, and PCA, Nelson-Siegel fit and convexity of the SR3 curve. |
| `check_markets_health` | Server/database health. |

### Outeredge Econ Data

| Tool | Use |
|---|---|
| `discover_economic_data` | Coverage and field conventions. Resolve identities in the history catalog or releases list. |
| `query_economic_calendar` | Scheduled events, including non-US sovereign auctions. For US results use `query_treasury_auctions`. |
| `query_economic_state` | Snapshot, surprises, revisions and event risk when exposed and promoted. If absent or unavailable, use releases and calendar for the relevant evidence. |
| `query_economic_releases` | Actual vs consensus, surprises, revisions. |
| `query_economic_history` | Catalog search, then series reads of official history. |
| `query_economic_quality` | Freshness/completeness/quality checks. |
| health tool as served in the live list | Server status (confirm name via discovery). |

### Outeredge Darth Feedor

Feedor's tool inventory, current signatures, parameter shapes, freshness and evidence semantics, raw-squawk lexical search, and progressive retrieval sequences are served by `get_news_guide`. Invoke it whenever you need the live contract; do not maintain a shadow list in this skill.

Canonical calls: `list_articles`, `get_article_bullets`, `get_article_detail`, `search_article_bullets`, `get_squawks`, `get_squawk_context`, `get_research`, `get_research_detail`, `check_news_health`.

Use Feedor when the question is about live squawks, curated newsletters, articles, thematic research across articles, or research PDFs. Route the workflow using §5 "News & Newsletter Research" above and `references/newsletter-research-workflows.md`.

### Outeredge PubFinance

| Tool | Use |
|---|---|
| `discover_public_finance` | Guide, catalogue, freshness, sources sections. |
| `query_public_finance_state` | One-call snapshot of current USD funding conditions. |
| `query_liquidity` | LCI / Fed liquidity / reference rates / repo / RRP by `series`. |
| `query_fiscal` | Daily/weekly fiscal flows and impulse. |
| `query_market_plumbing` | Primary dealer positions, settlement fails. |
| `query_treasury_debt` | Debt outstanding; TIC flows operation. |
| `query_treasury_auctions` | Auction results / calendar-proxy where served (confirm via `discover_public_finance`). |
| health tool as served in the live list | Server status (confirm name via discovery). |

---

## LCI Interpretation

| LCI | Regime | Read |
|---|---|---|
| > +1.5 | Very Loose | Abundant liquidity; risk assets structurally supported. |
| +0.5 to +1.5 | Loose | Above-average liquidity. |
| -0.5 to +0.5 | Neutral | No strong liquidity impulse. |
| -1.5 to -0.5 | Tight | Below-average; watch credit/rates vol. |
| < -1.5 | Very Tight | Scarce liquidity; systemic stress window. |

Pillars: Fiscal, Monetary, Plumbing (pillar weights are not published). Always identify which pillar drives the change from the returned contributions.

---

## Closing Pattern

End most analyses with a concise bottom line, what would change it, and one useful next layer:

> Bottom line: [1–3 sentence synthesis]. It would change if [verifiable observation]. The next useful check is [tool/layer] because [reason].

Do not ask repetitive confirmations for obvious next steps inside the same workflow. Ask only when there are two genuinely different directions, e.g. “options positioning or newsletter context?” Never close with two competing requests: an assistance proposal takes priority over the setup offer.
