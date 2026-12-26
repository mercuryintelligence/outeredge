---
title: Outeredge Workflows
description: Task-oriented workflows for market scans, deep dives, rates, liquidity, and newsletter research.
nav_order: 3
publish: true
---

# Outeredge Workflows

Use this guide when you know the market question but not the exact tool chain. Each workflow starts from `/outeredge` and then selects the right MCP layers.

> **Symbols:** always prefer an explicit contract (for example `ESH27`, `SR3H27`), for current prices and for its history. Use the continuous front, root plus `c1` (for example `ESc1`, `ZNc1`), for a long history across rolls, mainly in scripts, and in the tools that take no other form. For now `c1` bars have no bid or ask volume, VWAP, POC, VAH or VAL. Contract prices are raw and `c1` prices are back-adjusted, so do not mix the two. Bare roots are options roots only. See [[tool-reference]] for which tool takes which form.

## Workflow index

| Workflow | Best for | Example |
|---|---|---|
| Morning brief | Daily setup across calendar, regime, markets, liquidity, tape. | `/outeredge morning brief` |
| Market scan | Finding what is moving and what to inspect next. | `/outeredge market scan` |
| Instrument deep dive | Single-contract price, AMT, vol, options, catalysts. | `/outeredge deep dive ZN` |
| Rates and STIR | Treasury curve, SOFR/STIR, Fed-sensitive spreads. | `/outeredge rates and STIR` |
| Liquidity and public finance | LCI, fiscal/Fed/plumbing drivers. | `/outeredge liquidity` |
| Newsletter and research | Squawks, article stubs, search, synthesis. | `/outeredge newsletters on Treasury refunding` |

## Morning brief

Use this workflow to prepare the trading day across calendar risk, market regime, price action, liquidity, and live tape.

An Outeredge morning brief should read like a desk handoff: what matters today, what markets are already doing, which data releases can change the path, and whether liquidity or narrative context is reinforcing the move.

### When to use this workflow

Use it before the cash session, before a major macro event, or whenever a user asks for “today’s setup”, “morning note”, “what matters today”, or “quick brief”.

### Before you begin

- Invoke the skill with `/outeredge`.
- Treat yesterday’s tool outputs as stale.
- Use compact output unless the user explicitly asks for raw JSON.

### Steps

1. Pull calendar risk with `query_economic_calendar` (events operation, today, high importance).
2. Pull per-symbol regime reads with `query_volatility` (regime/symbols operations) and `query_correlations`.
3. Pull cross-asset movement with `query_market` (overview operation).
4. Add liquidity context with `query_public_finance_state` or `query_liquidity`.
5. Pull live tape with `get_squawks`.
6. If a theme dominates, call `get_squawk_context`.
7. Summarize only the highest-signal items.

### Example prompt

```text
/outeredge morning brief
```

### What good output looks like

A good brief has five blocks:

1. **Desk summary** — two or three sentences on the dominant setup.
2. **Event risk** — scheduled releases and consensus context.
3. **Market state** — strongest cross-asset moves and current regime reads.
4. **Liquidity backdrop** — whether liquidity is supportive, neutral, or restrictive.
5. **Tape watch** — the few live headlines or themes most likely to matter.

Example structure:

```text
Desk read: Risk is firmer but the move is rates-sensitive. Equity strength is concentrated in `NQH27` while Treasury futures are stabilising ahead of CPI. Liquidity is neutral-to-loose, so the tape has room to extend unless the data surprise reprices the front end.

Watch: CPI at 08:30 ET; `ZNH27` around value area high; RRP/fiscal impulse not a headwind today.
```

### Related tools

- [[tool-reference|query_economic_calendar]]
- [[tool-reference|query_volatility and query_market]]
- [[tool-reference|query_liquidity]]
- [[tool-reference|get_squawks and get_squawk_context]]

## Market scan

Use this workflow to identify what is moving across asset classes and decide where the next layer of analysis should go.

The goal is not to describe every contract. The goal is to rank the active complexes, identify leadership or divergence, and choose whether the user needs an equity, rates, FX, commodities, volatility, or news follow-up.

### When to use this workflow

Use it when the user asks “what’s moving?”, “give me a quick scan”, “how are markets trading?”, or when a conversation needs orientation before a deeper view.

### Before you begin

- Invoke `/outeredge`.
- Start broad before drilling into a complex.
- Avoid over-calling detailed tools until the scan identifies the active area.

### Steps

1. Pull `query_volatility` / `query_correlations` for per-symbol regime reads.
2. Pull `query_market` (overview operation) for tracked instruments and top movers.
3. Drill into the active complex with `query_market` (asset_class operation): `equity_index`, `treasury`, `fx`, `energy`/`metals`, or `stir` outrights (nine-class enum via `get_markets_guide` / `discover_market_data`).
4. Use `query_volatility` (symbols operation) only for outliers or when the move may be volatility-driven.
5. Summarize ranking, divergence, and next layer.

### Example prompt

```text
/outeredge market scan
```

### What good output looks like

A good scan answers three questions:

- What is the dominant asset-class move?
- Is the move broad or concentrated?
- What should we inspect next?

Example:

```text
The scan is rates-led: Treasury futures are firmer across the curve while equities are mixed and FX is quiet. The next useful layer is curve/STIR, not a generic equity deep dive, because the leadership is in the front end and belly.
```

### Related tools

- [[tool-reference|query_market]]
- [[tool-reference|query_volatility]]
- [[tool-reference|query_correlations]]
- [[tool-reference|discover_market_data]]

## Instrument deep dive

Use this workflow to analyse a single futures instrument through price, auction structure, volatility, options, and catalysts.

A good deep dive separates “price moved” from “the market accepted the move”. That distinction matters: a contract can rally into value and fail, break above value with strong acceptance, or chop inside value while volatility rises.

### When to use this workflow

Use it when the user asks for one instrument: an explicit contract such as `ZNH27`, or a market such as ES, crude or gold.

### Before you begin

- Invoke `/outeredge`.
- Keep an explicit contract if the user names one. Otherwise read `query_market` for the `c1` symbol (10-year note: `ZNc1`), take the active contract from the answer, and read bars from that contract. Bare `ZN` is only an options root.

### Steps

1. Pull `query_market` (symbol operation) for detailed market state (the Market Card). It takes the `c1` symbol, also when the question names a contract: `ZNc1` for `ZNH27`. If `continuation.active_contract` in the answer is not the named contract, steps 3 and 4 would describe another month: use only step 2 for the named contract and say so.
2. Pull `query_candles` (bars operation) for the contract: price path, volume, VWAP, POC and value area.
3. Pull `query_profiles` (snapshot operation) for auction structure: value, POC, profile type, tails, single prints, and session context.
4. Pull `query_volatility` (symbols/detail/regime operations) for realised vol, range statistics, volatility regime, and switch risk.
5. If options matter, pull `query_options` (state operation, bare root).
6. If a catalyst is suspected, pull `get_squawk_context` or recent `get_squawks`.
7. Conclude with directional state, invalidation area, and what would change the read.

### Example prompt

```text
/outeredge deep dive ZN
```

### What good output looks like

A strong deep dive includes:

- **Price state:** where the contract is relative to recent range/returns.
- **Auction state:** above/below/inside value, POC proximity, profile type, tails/single prints.
- **Volatility state:** quiet balance, expansion, compression, or regime-switch risk.
- **Catalyst state:** whether news/calendar explains the move.
- **Trading implication:** what confirms or invalidates the setup.

Example:

```text
`ZNH27` is bid but not yet cleanly accepted: price is pressing above value, but POC proximity remains close and the profile is not fully trend-like. If volatility expands while price holds above VAH, the read shifts from short-covering to accepted repricing.
```

### Related tools

- [[tool-reference|query_market]]
- [[tool-reference|query_candles]]
- [[tool-reference|query_profiles]]
- [[tool-reference|query_volatility]]
- [[tool-reference|query_options]]
- [[tool-reference|get_squawk_context]]

## Rates and STIR

Use this workflow for Treasury curve, SOFR/STIR, and Fed-pricing questions.

Rates analysis should identify which part of the curve is driving the move and whether short-rate pricing agrees with the Treasury futures complex.

### When to use this workflow

Use it for questions about Treasury futures from 2-year to ultra bond, curve steepening/flattening, SOFR packs, Fed cuts/hikes, front-end stress, or spread structures such as TUT, NOB, and FIX.

### Before you begin

- Invoke `/outeredge`.
- Separate futures-price moves from yield-curve interpretation.

### Steps

1. Pull `query_rates` (curve operation) for the full curve spread map.
2. Pull `query_rates` (curve_analysis operation) for targeted stance (for example TUT, NOB, FIX).
3. Pull `query_market` (asset_class operation, `treasury`) for outright Treasury futures.
4. Pull `query_rates` (stir operation) for SOFR calendars, butterflies, and event-sensitive spreads.
5. If needed, pull `query_rates` (stir_matrix operation, explicit contracts) for the full SR3 calendar-spread grid.
6. If macro timing matters, add `query_economic_calendar` (events, this week, high importance).

### Example prompt

```text
/outeredge rates and STIR
```

### What good output looks like

A good rates read says:

- whether the move is front-end, belly, or long-end led;
- whether the curve is bull/bear steepening or flattening;
- whether STIR confirms the same Fed path;
- which data release or Fed event can change the read.

Example:

```text
The curve read is belly-led bull flattening: `ZNH27` and `TNH27` are leading while the front end is less responsive. STIR is not pricing an aggressive near-term shift, so the move looks more duration-demand than immediate Fed repricing.
```

### Related tools

- [[tool-reference|query_rates]]
- [[tool-reference|query_market]]
- [[tool-reference|query_economic_calendar]]

## Liquidity and public finance

Use this workflow when the question is about liquidity, fiscal impulse, Treasury cash, Fed balance-sheet plumbing, repo/RRP, dealers, settlement fails, TIC, or public debt.

Outeredge’s PubFinance layer is designed to prevent vague “liquidity is good/bad” claims. It forces the answer into pillars: fiscal, monetary, and plumbing.

### When to use this workflow

Use it when the user asks about liquidity conditions, LCI, Treasury General Account, tax drains, RRP, repo, settlement fails, Treasury operations, primary dealers, TIC flows, or why risk assets may be supported or pressured by plumbing.

### Before you begin

- Invoke `/outeredge`.
- Start with the aggregate LCI before drilling into components.
- Check data freshness (`discover_public_finance`, freshness section) if the conclusion depends on very recent public data.

### Steps

1. Pull `query_public_finance_state` for broad PubFinance context.
2. Pull `query_liquidity` (series `lci`) for current LCI, regime, percentile, and pillar breakdown.
3. Drill fiscal if needed: `query_fiscal` (daily, weekly operations).
4. Drill monetary if needed: `query_liquidity` series `fed_liquidity`, `reference_rates`, `repo`, `rrp`.
5. Drill plumbing if needed: `query_market_plumbing` (primary_dealers, settlement_fails operations).
6. For foreign demand/debt: `query_treasury_debt` (tic_flows operation; default debt read). Auctions, where served: `query_treasury_auctions`.
7. Translate the driver into market impact: supportive, neutral, restrictive, or stress-sensitive.

### Example prompt

```text
/outeredge liquidity
```

### What good output looks like

A good liquidity read identifies the driver, not just the level:

```text
Liquidity is neutral-to-supportive, but the support is fiscal rather than plumbing-driven. LCI is above neutral because Treasury cash flows are adding impulse; RRP/repo conditions do not show acute stress. The market implication is supportive for risk unless front-end rates or settlement fails deteriorate.
```

### Related tools

- [[tool-reference|query_liquidity]]
- [[tool-reference|query_public_finance_state]]
- [[tool-reference|query_fiscal]]
- [[tool-reference|query_market_plumbing]]
- [[tool-reference|discover_public_finance]]

## Newsletter and research workflow

Use this workflow to move from live squawks to newsletter/article discovery, search, and synthesis.

Your agent can combine current tape with a curated article/newsletter archive without opening everything in full detail. The correct pattern is staged retrieval: discover lightweight stubs, enrich selected IDs, then expand by search only when the user wants thematic depth.

### When to use this workflow

Use it when the user asks what newsletters, research notes, or market commentary are saying about a topic. Also use it when live squawks mention a theme and the user wants deeper context.

### Before you begin

- Invoke `/outeredge`.
- Distinguish **live squawks** from **article archives**.
- Remember that `list_articles` with a query and `search_article_bullets` can return relevance-ranked older items. Dates matter.
- Do not call full article detail for many articles. Enrich selected IDs first.

### Steps

1. Start with live tape if the question is current: `get_squawks`.
2. Get AI-processed context if a live theme is visible: `get_squawk_context`.
3. Discover article stubs: `list_articles`.
4. Enrich selected IDs: `get_article_bullets`.
5. Open one article only if necessary: `get_article_detail`.
6. Search the archive by concept: `search_article_bullets`.
7. For deep research documents: `get_research`, then `get_research_detail` on one document.
8. Synthesize many pieces yourself from the staged results; label recency versus relevance.

### Example prompt

```text
/outeredge what are newsletters saying about Treasury refunding?
```

### What good output looks like

A good newsletter/research answer separates recency from relevance:

```text
Current tape: no major live refunding squawk in the last few hours.
Recent newsletter view: three recent pieces focus on coupon supply and term premium; two older but relevant pieces frame the issue through dealer balance-sheet capacity.
Consensus: refunding risk is less about the headline size and more about duration distribution and auction tails.
Dissent: one article argues liquidity is adequate if bill supply absorbs cash without pressuring coupons.
Market link: watch 10-year and bond futures, curve steepeners, and auction tail metrics.
```

### Common mistakes

- Treating archive results as breaking news.
- Opening full detail for 10+ articles instead of using bullets first.
- Ignoring dates when the query is similarity-ranked.
- Mixing live squawks and newsletters without labeling them.

### Related tools

- [[tool-reference|get_squawks]]
- [[tool-reference|get_squawk_context]]
- [[tool-reference|list_articles]]
- [[tool-reference|get_article_bullets]]
- [[tool-reference|get_article_detail]]
- [[tool-reference|search_article_bullets]]
- [[tool-reference|get_research]]
