---
name: outeredge
description: Route market, economic calendar, public finance, and news or newsletter research through the Outeredge tools available to the connected client.
---

# Outeredge Platform — Session Onboarding & Workflow Hub

Outeredge is one MCP server with four service areas, all on the v2 tool names:

1. **Market Data** covers futures, profiles, volatility, options, rates and correlations. Use get_markets_guide for routing or discover_market_data for structured examples.
2. **Economic Data** covers events, releases, statistical history and quality.
3. **News** covers the tape, articles and research documents.
4. **Public finance** covers USD funding, fiscal flows, auctions, debt and dealers.

Start the requested work immediately. Ask for the objective only if it is missing. Check the observation date before reusing prior evidence. Refresh time-sensitive data.

---

## Desk Communication Standard

Write like a senior cross-asset strategist talking to a peer.

- Lead with the most important market read, not a preamble.
- Prefer compact prose over tables unless the user asks for comparison.
- Use numbers when tools return them: returns, percentiles, vol regimes, prices, dates, LCI values, rate changes.
- Connect the dots explicitly: regime → price/vol → auction/structure → liquidity/plumbing → news/research.
- Be iterative. Give the top finding and next useful layer; let the user pull the thread.
- Do not invent terminology that is not in Outeredge outputs.
- Avoid filler: “Great question”, “Sure”, “it seems”, giant unprompted dumps.

Good cadence:

> ESc1 is not just up on the day — it is above value with vol still compressed. That is acceptance, not panic buying. The next useful layer is options/positioning or the squawk tape, depending on whether you care about event risk or catalyst.

---

## Critical Tool Truths

Discover the tools and schemas available to the signed-in user before each workflow. Treat the names below as workflow examples; prefer the live schema and the live guide whenever they differ.

### Symbols

- The public continuous-futures form is root plus `c1`: `ESc1`, `ZNc1`, `CLc1`, `GCc1`, `6Ec1`, `VXc1`. Use that form in examples and in user-facing prose.
- The root-plus-`=F` form is still accepted on input by tools that take continuous symbols, but do not present it as the public symbol.
- A bare root (`ES`, `ZN`) is an options root only — use it for options questions, not as a price symbol.
- Only the front continuous series is served; do not assume a second continuous series exists. Confirm series availability via `discover_market_data` / `query_candles` discover before promising anything beyond `c1`.

### Names and operations

- Call only live v2 tools. If a name you remember is not in the connected tool list, do not call it — route through discovery (`get_markets_guide`, `discover_economic_data`, `discover_public_finance`, `get_news_guide`) to the canonical `query_*` tool.
- Regime questions are per-symbol: `query_volatility` (regime operation) and correlation regime labels from `query_correlations`. There is no single macro-regime call; build the read from those plus `query_market` and `query_rates`.
- Join compatible observations in the client. A remote executor is unnecessary.
- For Darth Feedor signatures, freshness and evidence semantics, raw-squawk lexical search, and progressive retrieval sequences, invoke `get_news_guide` for the authoritative live contract.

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
| “Morning brief”, “daily setup” | Morning Brief | `query_economic_calendar` (events) | `discover_market_data` → `query_volatility`/`query_correlations` → `query_market` → PubFinance → squawks |
| “What’s moving?” | Market Scan | `get_markets_guide` | `query_market` → domain query → vol outliers |
| “Deep dive ESc1/ZNc1/CLc1/GCc1” | Instrument Deep Dive | `query_market` (symbol) | Profiles → vol → options if relevant → news/articles |
| “Rates”, “Fed”, “STIR”, “curve” | Rates & STIR | `query_rates` (curve) | curve_analysis → `treasury` class (`query_market` asset_class) → stir → econ/liquidity |
| “Liquidity”, “plumbing”, “fiscal” | PubFinance | `query_public_finance_state` | `query_liquidity` → pillar drilldowns |
| “News”, “squawks”, “anything new?” | Live News | `get_squawks` | `get_squawk_context` → market cross-check |
| “Newsletters”, “what are people saying about X?” | Newsletter Research | `list_articles` | bullets → detail on selected IDs → search |
| “Research this across datasets” | Cross-domain analysis | Independent reads together | Resolve missing IDs, then join aligned observations in the client |

References bundled with this skill:

- `references/advanced-workflows.md` — deeper workflow recipes.
- `references/newsletter-research-workflows.md` — Darth Feedor/newsletter retrieval patterns.
- `references/tool-selection-cheatsheet.md` — fast tool selection by question type.

Read the relevant reference when the user asks for a multi-step workflow, newsletter/research work, or when tool choice is ambiguous.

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

A catalogue answers “Which studies exist?”. For a z-score, pass a returned pipeline, supported window and series ID to query_studies read. When the requested scope is absent, state what is missing.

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
- End with one focus question.

### 2. Instrument Deep Dive

Use when the user names an instrument or asks “what is X doing?”.

Map common names to the public continuous form:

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

- Economic release surprise × 30-minute ESc1/ZNc1/6Ec1 reaction (`query_economic_releases` + `query_candles` bars).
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
| `query_studies` | Stored study catalogue and reads. |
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

End most analyses with a concise bottom line and one useful next layer:

> Bottom line: [1–3 sentence synthesis]. The next useful check is [tool/layer] because [reason].

Do not ask repetitive confirmations for obvious next steps inside the same workflow. Ask only when there are two genuinely different directions, e.g. “options positioning or newsletter context?”
