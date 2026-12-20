# Outeredge Advanced Workflows

Use these as flexible workflows with the tools available in your connected client: fetch the first layer, state the key tension, then let the user steer depth.

Symbols use the public continuous form, root plus `c1` (for example `ESc1`, `ZNc1`). Bare roots are options roots only.

## 1. Morning Brief

Purpose: build a concise daily market briefing.

Sequence:
1. `query_economic_calendar` (events, today, high importance) — calendar risk first.
2. `discover_market_data` (domains section) then `query_volatility` / `query_correlations` — per-symbol regime reads.
3. `query_market` (overview operation) — cross-asset snapshot.
4. `query_public_finance_state` or `query_liquidity` — liquidity/plumbing frame.
5. `get_squawks` and optionally `get_squawk_context` — fresh tape.

Output: 3–5 paragraphs, no giant table. Lead with the highest-impact tension: data risk, regime contradiction, liquidity impulse, or obvious outlier.

## 2. Instrument Deep Dive

Purpose: answer “what is ESc1/ZNc1/CLc1/GCc1 doing?” with structure, not just price.

Sequence:
1. Normalize the symbol (`gold` → `GCc1`, `crude` → `CLc1`, `10y` → `ZNc1`).
2. `query_market` (symbol operation) — price, returns, range, session state (Market Card).
3. `query_profiles` (snapshot operation) — POC, value area, day/profile type, single prints, tails.
4. `query_volatility` (symbols / detail / regime operations) — vol regime, realised vol, switch risk.
5. `query_options` (state operation, bare root) — use when event risk, vol regime, or positioning matters.
6. `get_squawk_context` / article tools — only if the move needs narrative context.

Output frame: **price**, **auction**, **vol**, **catalyst**, **bottom line**.

## 3. Rates and STIR

Purpose: connect curve, front-end pricing, and macro/liquidity catalysts.

Sequence:
1. `query_rates` (curve operation) — full curve map.
2. `query_rates` (curve_analysis operation) — targeted spreads (for example TUT, NOB, FIX) or stance filter.
3. `query_market` (asset_class operation) — Treasury futures complex.
4. `query_rates` (stir operation) — SOFR calendars/butterflies/EF spreads.
5. `query_economic_calendar` — releases and central-bank events.
6. `query_liquidity` series `fed_liquidity` — liquidity backdrop.

Output: describe whether the move is front-end-led, belly-led, long-end-led, bull/bear steepening/flattening, and what catalyst would validate or fade it.

## 4. PubFinance / Liquidity Plumbing

Purpose: separate fiscal, monetary, and plumbing contributions instead of treating “liquidity” as one number.

Sequence:
1. `query_public_finance_state` — broad one-call snapshot.
2. `query_liquidity` with series `lci` — regime and percentile.
3. If fiscal is the driver: `query_fiscal` operations `daily` / `weekly`.
4. If monetary is the driver: `query_liquidity` series `fed_liquidity` / `reference_rates` / `repo` / `rrp`.
5. If plumbing is the driver: `query_market_plumbing` operations `primary_dealers` / `settlement_fails`.
6. For foreign demand/debt stock: `query_treasury_debt` operation `tic_flows` and its default debt read. Freshness: `discover_public_finance` freshness section.

Output: explicitly say which pillar is doing the work and whether the impulse is likely transient, seasonal, or structurally market-relevant.

## 5. Cross-Domain Quant Check

There is no code-execution tool. Join data with sequential MCP calls and compute the join explicitly in your reply. Good cases:

- CPI/NFP surprise versus ZNc1/ESc1 reaction windows.
- Multi-instrument correlations from candles (`query_candles` bars, then `query_correlations`).
- Newsletter/news event windows versus futures returns.
- Econ history trend plus market reaction.
