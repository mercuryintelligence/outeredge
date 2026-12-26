---
title: Outeredge Tool Reference
description: Source-backed reference for the live Outeredge v2 MCP tools, operations, and guardrails.
nav_order: 4
publish: true
---

# Outeredge Tool Reference

This is the public, source-backed MCP tool reference for the live v2 tool surface. Tools are grouped by service. Use [[workflows]] for task routing; use this page for canonical tool names and operations. Exact arguments, enums, limits, and freshness semantics are served live by each service's guide/discovery tool — prefer the live schema when it differs from this page.

> **Symbols:** an explicit contract is root, month letter and two-digit year (for example `ESH27`, `SR3H27`) and serves raw traded prices. The continuous front is root plus `c1` (for example `ESc1`, `ZNc1`, `VXc1`) and is back-adjusted across rolls. The root-plus-`=F` form is still accepted on input where a continuous symbol is taken, but `c1` is the public form. A bare root (`ES`, `ZN`) is an options root only. `query_candles` (bars) and `query_rates` (stir_matrix) take explicit contracts; `query_market`, `query_volatility`, `query_correlations` and `query_profiles` take the `c1` form, and `query_profiles` (volume_profile) also takes a `contract`. There is no `c2`: name the next contract instead.

> **Tip:** Prefer compact/toon output for interactive agent sessions unless raw JSON is explicitly needed, where the live tool offers it.

## Service map

| Service | What it covers |
|---|---|
| Market Data | Futures prices and Market Cards, AMT profiles, per-symbol volatility regimes, correlations, Treasury curve and STIR spreads, candles, futures options, stored studies. |
| Econ Data | Economic calendar, released actuals versus consensus, official BLS/BEA/FRED history, data quality, event risk. |
| Darth Feedor | Live squawks, rolling squawk context, articles/newsletters, bullet search, research documents. |
| PubFinance | LCI and Fed liquidity, reference rates, repo/RRP, fiscal flows, Treasury debt and TIC, dealer positions, settlement fails, source freshness. |

## Market Data tools

Start with `get_markets_guide` (operating guide and catalogue), then call the domain `query_*` tool. `discover_market_data` is the older catalogue entry point (`get_markets_guide` preferred; only `discover_market_data` lists structured workflows, formats, and examples) and may be removed in a future release — prefer `get_markets_guide` — so its remaining domains/symbols uses are transitional.

### Quick selection

- Broad scan: `query_market` (overview operation); by complex: `query_market` (asset_class operation).
- Single instrument: `query_market` (symbol operation, the Market Card).
- Auction structure: `query_profiles` (snapshot operation).
- Volatility / per-symbol regime: `query_volatility` (overview, symbols, detail, regime, history operations).
- Correlations: `query_correlations` (summary, matrix, search, pairs, detail, history operations).
- Curve / STIR: `query_rates` (curve, curve_analysis, stir, stir_matrix, history operations).
- Options: `query_options` (state operation by default; smile, term, changes, chain, history, distribution, exposure, surface also served — confirm via guide).
- Bars: `query_candles` (discover, then bars operation).
- Stored studies: `query_studies` (catalogue, then read operation).

### Tools

#### `query_market`

Current prices, session levels, and the Market Card. Operations: `overview` (core symbols, or all), `asset_class` (one of nine classes: `equity_index`, `treasury`, `stir`, `energy`, `metals`, `fx`, `volatility`, `agriculture`, `eurex_rates`), `symbol` (one symbol, or the Market Card for 1–8 symbols with the blocks named in `include`). Compact view available on overview/asset_class.

#### `query_volatility`

Volatility levels, percentile ranks, range statistics, and the volatility regime per symbol. Operations: `overview` (default), `asset_class`, `symbols`, `detail`, `regime`, `history` (1–10 roots, bounded rows). This is the per-symbol regime surface; there is no cross-asset macro-regime call.

#### `query_correlations`

Pairwise correlations, regime labels, and history. Operations: `summary` (core pairs plus strongest/weakest/least-stable), `matrix`, `search`, `pairs`, `detail` (explicit scope required), `history` (named pairs).

#### `query_rates`

Treasury curve spreads and STIR spreads. Operations: `overview`, `curve`, `curve_analysis`, `stir`, `stir_matrix` (explicit contracts required), `history` (spread ids, time range with time zone, resolution, cursor paging).

#### `query_options`

Stored end-of-day futures-options analytics. `state` (default) carries 30/60-day IV; also `smile`, `term`, `changes`, `chain`, `history`, `distribution`, `exposure`, `surface`. Take the bare root (for example `ZN`), not the continuous `c1` form.

#### `query_candles`

OHLCV bars per symbol and interval, for an explicit contract (raw prices) or the `c1` series (back-adjusted). Always prefer the explicit contract, also for its history: its bars carry bid and ask volume, VWAP, POC and value area, and for now `c1` bars do not. Use `c1` for a long history across rolls, mainly in scripts. For now, SR3 and ZQ contracts have no stored bars: while the market is open only the bar that is still forming is served, and while it is closed the read is refused with `data_limit`. `discover` lists the continuous series that exist (symbol, interval, scope) and does not list explicit contracts; `bars` returns one symbol and interval, newest first. Scope `eth` is the full exchange day (default), `rth` the cash hours; `c1` has `eth` only.

#### `query_profiles`

Finished TPO profiles per symbol and session. Operations: `snapshot` (default), `history`, `distribution`, `levels`, `volume_profile`. One symbol and one phase per call: `AMT_DAY`, `AMT_EVENING`, or `POST_DAY`.

#### `query_studies`

Stored quantitative-study results. `catalogue` (default) lists served pipelines with series ids, windows, limits, freshness, and status; `read` returns one pipeline and its series, newest trade date first. Served now: `zscore` (15 Treasury curve spreads, 20 days), and three studies of the SR3 curve: `pca_curve` (level, slope and curvature of the daily changes), `ns_stir` (a smooth Nelson-Siegel curve and the distance of each contract from it) and `futures_convexity` (the convexity part of each futures rate, in bp).

#### Discovery and health

- `get_markets_guide` — the operating guide and catalogue sections. Call first when unsure which tool or argument to use.
- `discover_market_data` — older catalogue entry point (`get_markets_guide` preferred): domains, symbols, sessions, asset classes, fields, freshness, plus structured workflows, formats, and examples unique to this tool. May be removed in a future release — prefer `get_markets_guide`; remaining uses transitional.
- `check_markets_health` — both market databases probed at once. Prefer it over the older health entry point, which is retained for existing callers.
- `check_market_data_health` — the older health entry point, kept for existing callers; use `check_markets_health` instead.

## Econ Data tools

Start with `discover_economic_data` (guide sections; the indicators section is the identity lookup), then call the relevant `query_*` tool.

### Quick selection

- Scheduled events: `query_economic_calendar` (events operation; named window or date range, importance/country/event-kind filters).
- How a release came out: `query_economic_releases` (list, detail, record operations; actual vs consensus, surprise, revisions).
- Official history: `query_economic_history` (catalog search, then series read by exact identity copied from the catalog).
- Quality/freshness: `query_economic_quality` (summary, detail operations).
- Cross-indicator state and event risk: `query_economic_state` (snapshot, surprises, revisions, event_risk operations).

### Tools

#### `discover_economic_data`

Capability guide and sections (domains, workflows, indicators, fields, formats, freshness, statuses, examples). Returns no data values.

#### `query_economic_calendar`

Scheduled events in a window: releases, central-bank meetings and speeches, auctions, holidays, each with actual/forecast/previous as last collected. The `events` operation is the canonical calendar read.

#### `query_economic_releases`

Release facts by release key: actual against pre-release consensus and previous, raw and standardized surprise, later revisions. Call `list` first; pass only the keys needed to `detail`/`record`.

#### `query_economic_history`

Official statistical history (FRED, BLS, BEA, with calendar actuals as fallback). Search with the `catalog` operation, then read one series with the `series` operation using the exact identity from the catalog.

#### `query_economic_quality`

Data-quality checks (freshness, completeness, outliers, source agreement) over the economic series.

#### `query_economic_state`

Snapshot, surprises, revisions, and event-risk views across indicators.

#### Health

Call the Econ service's health tool as named in the connected client's live tool list; confirm the name via `discover_economic_data` rather than assuming a shared name across services.

## Darth Feedor tools

Start with `get_news_guide` for the live contract (signatures and semantics change there first). Canonical calls:

### Quick selection

- Live tape: `get_squawks`, then `get_squawk_context` for the processed rolling view.
- Newsletter discovery: `list_articles` (stubs, phase 1), then `get_article_bullets` on selected IDs (phase 2), then `get_article_detail` on one article only when needed (phase 3).
- Concept/archive search: `search_article_bullets` — relevance-ranked, not recency-ranked; check dates.
- Research documents: `get_research`, then `get_research_detail` for one document.
- Consensus and dissent over many articles (more than about 15): `aggregate_articles`.
- More on one thread from a seed article: `article_graph`.
- Full coverage of one theme: `progressive_article_search`.

### Tools

#### `list_articles`

Lightweight article stubs for discovery (id, title, source, date, category, thesis, bullets, tags) — never the full summary. With a query, results are similarity-ranked and may be old; without one, recent-first.

#### `get_article_bullets`

Enriched bullets for selected article IDs (adds analytical fields beyond the stubs). Use after selecting candidate IDs from `list_articles`.

#### `get_article_detail`

Full analytical summary for one article. Deep-dive only; do not fan out across many articles.

#### `search_article_bullets`

Full-text search inside article bullet points across the archive. Relevance-ranked — always inspect the date before presenting a result as current context.

#### `get_squawks`

Raw squawks from the live channels, newest first, with lexical `query` filtering available.

#### `get_squawk_context`

AI-processed rolling squawk context (dashboard/topic views). Use when themes matter more than raw items.

#### `get_research` / `get_research_detail`

Financial research documents (PDF-sourced): list with `get_research`, open one with `get_research_detail`. Pull only when newsletter coverage is insufficient.

#### `aggregate_articles`

A deterministic briefing over many articles: per-article stubs plus the tags that recur across them. No new analysis is generated. Filters: since_days or date_from/date_to, `category`, `source`, `tags` with tag_match (`any`/`all`). `limit` defaults to 50, max 100; start with 30.

#### `article_graph`

Articles related to one seed article_id by shared tags, balanced for diversity. `limit` default 10, max 20; min_shared_tags default 1; mmr_lambda from 0 to 1, default 0.7 (lower is more diverse). Relatedness is tag overlap, not semantic similarity.

#### `progressive_article_search`

A broad sweep on one theme from seed_query (fuzzy title match), following shared tags within the window. since_days default 7, max 90; max_depth default 2, max 3; max_articles default 10, max 25; token_budget default 8000, max 20000. Older material can appear: check published_at.

#### Guide and health

- `get_news_guide` — the live Feedor contract.
- `check_news_health` — Feedor server/database health.

## PubFinance tools

Start with `discover_public_finance` (guide, catalogue, freshness, sources sections), then call the relevant `query_*` tool. Every query answers with an envelope (`meta` with status and as-of clock, `page`, `data`, `warnings`, `next_action`).

### Quick selection

- Everything in one call: `query_public_finance_state` (snapshot operation).
- LCI / Fed liquidity / reference rates / repo / RRP: `query_liquidity` with the `series` argument (`lci`, `fed_liquidity`, `reference_rates`, `repo`, `rrp`); operations `summary` (default), `latest`, `history`.
- Fiscal pillar: `query_fiscal` operations `latest` (default), `daily`, `weekly`.
- Plumbing pillar (dealers, fails): `query_market_plumbing` operations `settlement_fails` (default), `primary_dealers`.
- Debt stock and foreign demand: `query_treasury_debt` (default debt read; `tic_flows` operation).
- Auctions, where served: `query_treasury_auctions` (results, calendar-proxy operations; confirm availability in the `discover_public_finance` catalogue).
- Freshness: `discover_public_finance` freshness section.

### Tools

#### `discover_public_finance`

Capability catalogue: which query tool answers what, its operations, series, and fields (`guide`, `catalogue`, `freshness`, `sources` sections). The freshness section reads live source dates.

#### `query_public_finance_state`

One bounded snapshot of current USD funding conditions (LCI, Fed liquidity, fiscal, reference rates components, each with its own as-of and stale flag).

#### `query_liquidity`

USD liquidity conditions by series: `lci` (value, averages, regime, pillar contributions, percentile), `fed_liquidity` (balance sheet, net liquidity, IORB_Rate in percent), `reference_rates` (SOFR, EFFR, BGCR, TGCR, OBFR), `repo` and `rrp` (operations). Operations: `summary` (default, interpreted snapshot), `latest`, `history`.

For SOFR minus IORB, fetch SOFR_Rate from reference_rates and IORB_Rate from fed_liquidity in parallel. SOFR in fed_liquidity may be forward-filled. Check the SOFR as_of date and stale flag, then match the IORB record_date before computing a spread.

#### `query_fiscal`

Daily and weekly Treasury fiscal flows: spending, taxes, net fiscal impulse, TGA balance, pressure/stance indices. Operations: `latest` (default daily row), `daily`, `weekly`.

#### `query_market_plumbing`

Funding-market stress from weekly data: `settlement_fails` (Treasury fails, z-score) and `primary_dealers` (dealer net positions).

#### `query_treasury_debt`

Debt to the Penny (total, held by the public, intragovernmental) by default; `tic_flows` operation returns monthly net foreign flows (total, private, official) with averages — negative means net selling.

#### `query_treasury_auctions`

Treasury auction results (default) and a historical calendar-proxy pattern. Confirm the tool is served in the connected list via `discover_public_finance` before relying on it.

#### Health

Call the PubFinance service's health tool as named in the connected client's live tool list; confirm the name via `discover_public_finance` rather than assuming a shared name across services.
