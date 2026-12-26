# Outeredge Advanced Workflows

Use these as flexible workflows with the tools available in your connected client: fetch the first layer, state the key tension, then let the user steer depth.

Symbols: always prefer the explicit contract (`ESH27`, `SR3H27`), for current prices and for its history: it serves raw prices with bid and ask volume, POC and value area. Root plus `c1` (`ESc1`, `ZNc1`) is the back-adjusted continuous front, for long history across rolls and for the tools that take no other form. SKILL.md, section Symbols, lists which tool takes which form. Bare roots are options roots only.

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

Purpose: answer “what is ES doing?” or “what is `ZNH27` doing?” with structure, not just price.

Sequence:
1. Keep a contract the user names (`ZNH27`) and use the `c1` symbol of its market in steps 2 to 4, because those tools take no contract as `symbol`. For a market name, use its `c1` symbol (`gold` → `GCc1`, `crude` → `CLc1`, `10y` → `ZNc1`) in step 2 and take the active contract from the answer (`continuation.active_contract`).
2. `query_market` (symbol operation, `c1` form) — price, returns, range, session state (Market Card). Read bars and history from the contract with `query_candles`. If the active contract is not the one the user named, use only `query_candles` for the named one and say so.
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

Run independent reads together and align observations in the client. Use the connected schemas and the smallest sufficient response.

### SOFR, policy, futures and options

For a broad literature review, assign the narrative branch to one [research worker](delegated-research.md) while the parent runs the quantitative reads. Ask for dated evidence, conflicting explanations and missing summaries. The parent skips document calls already assigned. A fixing alone needs no worker.

1. For SOFR versus IORB, read reference_rates SOFR_Rate and fed_liquidity IORB_Rate in parallel and match observation dates as in the main skill. Read the required overnight fixings, policy calendar and STIR snapshots together with term information for SR3 options. If correlation is requested, check compatible pair coverage in the same group. Include research or squawks only for a requested narrative.
2. Use the returned spread IDs for history. Match each option expiry and underlying future to the term result before requesting smile, distribution or exposure. Read independent selections together. Check observation times, stale flags, price versus rate terms and quote conventions. Keep policy expectations separate from realized overnight rates.
3. Fill material gaps only. If the first two expiries lack analytics, look for the exact requested identity in term. Report unavailable coverage instead of substituting a contract. Compare correlation estimates only for compatible transformations, sampling, horizons and sessions. For custom estimates align independent series, report sample size and distinguish observations from inference.

For a single fixing spread, use only the two-field query_liquidity call in SKILL.md.

### CPI and the ES / ZN reaction

Keep the event time and bar calculations with the parent. If the user also requests a news chronology, pass the verified event time and timezone to one worker to screen the tape while the parent reads the bars. Identify later corrections separately.

Read query_economic_releases list and, if the active contracts are not known, query_market for both instruments. Once publication time is verified, request bars of the two contracts active at that time concurrently. Read selected release keys in detail only if needed. Use record for revisions. Distinguish the information available at publication from later revisions. Verify that bar coverage spans the event before measuring a response.

### Custom statistics

Prefer query_correlations matrix when its method fits. Otherwise fetch each series independently, page each stream in cursor order, align timestamps and transformations and count usable observations. Do not subtract estimates with incompatible methods. See [the client example](client-reads.md) for bounded retrieval.
