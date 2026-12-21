---
name: outeredge
description: Route market, economic calendar, public finance, and news or newsletter research through the Outeredge tools available to the connected client. Also handles "Set up Outeredge": optional device-local preferences, briefs and session follow-up.
---

# Outeredge Platform — Session Onboarding & Workflow Hub

Outeredge is one MCP server with four service areas, all on the v2 tool names:

1. **Market Data** — futures prices, per-symbol volatility regimes, AMT profiles, correlations, curve/STIR, candles, futures options. Start with `get_markets_guide`, then the `query_*` domain tools (`discover_market_data` is the older catalogue entry point — `get_markets_guide` is preferred; only `discover_market_data` lists structured workflows, formats, and examples — and it may be removed in a future release — prefer `get_markets_guide` — so its remaining domains/symbols uses are transitional).
2. **Econ Data** — economic calendar, released actuals versus consensus, official history, data quality, event risk. Start with `discover_economic_data`.
3. **Darth Feedor** — live squawks, rolling context, articles/newsletters, progressive search, research docs. Start with `get_news_guide`.
4. **PubFinance** — LCI, Fed liquidity, fiscal flows, repo/RRP, reference rates, dealers, settlement fails, TIC, debt. Start with `discover_public_finance`.

Always fetch fresh data. Treat all prior market data in the conversation as stale unless it was pulled moments ago.

---

## Operating Rules

Answer the immediate question first. Offer a short optional setup after the first useful result. Respect a skip. Load only relevant user-approved context. Treat saved preferences as a starting point and past market views as dated hypotheses.

For material interpretations, test the strongest plausible alternative with evidence that could distinguish it. Explain why a cross-market observation matters. Separate observation, attributed views and inference. State what could change the assessment. Never manufacture dissent, infer causation from a correlation, or issue orders.

Use the client's best available in-chat or side-panel visual for analytical evidence. Show the first useful view early and update it as results arrive. Preserve units, timestamps, coverage and warnings. Keep one coherent session view.

For an assisted session, offer a ready-to-paste goal or recurring prompt appropriate to the host. Include conditions, limits and an end time. Wait for explicit activation. Never claim background monitoring without a running mechanism.

Use the connected MCP client for reads before considering separate authentication. Delegate bounded evidence gathering only where allowed. Own numerical methods, verification and the final answer.

### Session start

- **A request is present** (a value, chart, study or brief): start that work. Ask no profile questions first. A question needed to identify an instrument or a period is still fine.
- **The skill is invoked with no request**: offer three actions in the user's language: *Give me a brief*, *Set up in three questions*, *Use without saving*. Setup can be started at any time with "Set up Outeredge" or the same words in the user's language.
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

> ESc1 is above yesterday's value area while realised vol stays in the low regime (query_profiles, query_volatility, 14:30 UTC). One reading is acceptance; a thin holiday session would look the same. Volume relative to recent sessions separates the two; that read is not in yet.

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
- There is no code-execution tool. Cross-domain joins are sequential `query_*` calls with the join computed explicitly in your reply.
- For Darth Feedor signatures, freshness and evidence semantics, raw-squawk lexical search, and progressive retrieval sequences, invoke `get_news_guide` for the authoritative live contract.

### Health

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
| “Research this across datasets” | Cross-domain Analysis | sequential `discover_*` / `query_*` calls | join results explicitly; no code-execution tool exists |

References bundled with this skill:

- `references/setup.md` — first run, optional three questions, deferral, what may be saved and where.
- `references/research-method.md` — exploration levels, contrary evidence, the five checks.
- `references/advanced-workflows.md` — deeper workflow recipes.
- `references/newsletter-research-workflows.md` — Darth Feedor/newsletter retrieval patterns.
- `references/tool-selection-cheatsheet.md` — fast tool selection by question type.

Read the relevant reference when the user asks for a multi-step workflow, newsletter/research work, or when tool choice is ambiguous.

---

## Default Sequencing

For broad market analysis:

1. `get_markets_guide` (domains/tool_roles sections; `discover_market_data` for structured workflows, formats, examples) — confirm domains/operations available, then `query_volatility` / `query_correlations` for per-symbol regime reads.
2. `query_market` (overview operation) — cross-asset price snapshot for the symbols in scope.
3. Zoom by complex with `query_market` (asset_class operation; confirm the class values via discovery):
   - `equity_index`, `treasury`, `energy`, `metals`, `fx`, `stir` outrights (nine-class enum: equity_index, treasury, stir, energy, metals, fx, volatility, agriculture, eurex_rates).
4. Structure/risk:
   - `query_profiles` (snapshot operation) for auction context (POC, value area, day type).
   - `query_volatility` (symbols/detail/regime operations) for vol regime and switch risk.
   - `query_correlations` (matrix operation) for cross-asset regime confirmation.
   - `query_candles` (bars operation) when bar-level detail around an event matters.
5. Plumbing:
   - `query_public_finance_state`, then `query_liquidity`.
   - Drill into fiscal (`query_fiscal`), Fed liquidity / reference rates / repo / RRP (`query_liquidity` series), dealers/fails (`query_market_plumbing`), TIC/debt (`query_treasury_debt`) only when relevant.
6. News/research:
   - live: `get_squawks` and `get_squawk_context`.
   - newsletters/articles: `list_articles` → `get_article_bullets` → `get_article_detail` only on selected IDs.

---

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

Call chain:

```text
query_economic_calendar (events, today, high importance)
get_markets_guide (domains section)
query_volatility / query_correlations (per-symbol regime reads)
query_market (overview operation)
query_public_finance_state (or query_liquidity)
get_squawks
```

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

Map common names to the public continuous form:

- S&P / SPX → `ESc1`
- Nasdaq → `NQc1`
- Russell → `RTYc1`
- 2Y/5Y/10Y/bond/ultra → `ZTc1` / `ZFc1` / `ZNc1` / `ZBc1` / `UBc1`
- crude/oil → `CLc1`
- natural gas → `NGc1`
- gold/silver → `GCc1` / `SIc1`
- euro/yen/pound/swiss → `6Ec1` / `6Jc1` / `6Bc1` / `6Sc1`

Call chain:

```text
query_market (symbol operation)
query_profiles (snapshot operation)
query_volatility (symbols/detail/regime operations)
```

Optional:

```text
query_options (state operation, bare root)
get_squawk_context
list_articles(query="<theme>", since_days=14, limit=10)
```

Output frame:

1. Price/range.
2. Auction structure.
3. Vol/risk.
4. Catalyst/news if needed.
5. Bottom line in 1–3 sentences.

### 3. Rates & STIR

Use for rates, Fed pricing, curve shape, inversions, steepeners/flatteners.

Call chain:

```text
query_rates (curve operation)
query_rates (curve_analysis operation)
query_market (asset_class operation, `treasury`)
query_rates (stir operation)
```

Use `query_rates` (stir_matrix operation, explicit contracts) when the user wants a full SR3 calendar grid. Add `query_economic_calendar` and PubFinance when catalysts/liquidity matter.

Output should say whether the move is front-end-led, belly-led, long-end-led, bull/bear steepening/flattening, and what would validate/fade it.

### 4. PubFinance / Liquidity Plumbing

Use when the user asks about liquidity, fiscal impulse, Fed balance sheet, RRP, SOFR/EFFR, dealers/fails, TIC, or Treasury plumbing.

Call chain:

```text
query_public_finance_state
query_liquidity (series lci)
```

Then drill by pillar (operations/series as served — confirm via `discover_public_finance` catalogue):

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

### 6. Cross-Domain Analysis (sequential tools)

There is no code-execution tool: join across services with sequential calls and join the results explicitly in your reply. Good cases:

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
| `discover_economic_data` | Guide sections; indicator identity lookup. |
| `query_economic_calendar` | Scheduled events in a window (events operation). |
| `query_economic_releases` | Actual vs consensus, surprises, revisions. |
| `query_economic_history` | Catalog search, then series reads of official history. |
| `query_economic_quality` | Freshness/completeness/quality checks. |
| `query_economic_state` | Snapshot, surprises, revisions, event risk. |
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
