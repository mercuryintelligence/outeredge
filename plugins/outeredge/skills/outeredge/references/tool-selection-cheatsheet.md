# Outeredge Tool Selection Cheatsheet

| Question | Start with | Then use |
|---|---|---|
| What is the regime for this symbol? | `query_volatility` (regime operation) | `query_correlations` regime labels, `query_market` |
| What is moving? | `query_market` (overview) | `query_market` (asset_class), `discover_market_data`, `query_volatility` |
| Why is ES, ZN, crude or gold moving? | `query_market` (symbol operation) | `query_profiles` (snapshot), `query_volatility`, `get_squawks` |
| Is this a breakout or balance? | `query_profiles` (snapshot) | `query_volatility`, `query_candles` (bars) |
| Where did a market trade, now or in the past? | `query_candles` (bars, explicit contract such as `ESH27`) | `query_rates` (history) for an SR3 spread; `c1` bars only for a long history across rolls |
| Is vol dangerous? | `query_volatility` | `query_correlations` (matrix), `query_options` (state) |
| What is the curve doing? | `query_rates` (curve) | `query_rates` (curve_analysis), `query_market` (asset_class) |
| What is the front end pricing? | `query_rates` (stir) | `query_rates` (stir_matrix) |
| What data is on deck? | `query_economic_calendar` (events) | `query_economic_releases`, `query_volatility` |
| What is liquidity doing? | `query_public_finance_state` | `query_liquidity`, pillar drilldowns (`query_fiscal`, `query_market_plumbing`) |
| What is in the news now? | `get_squawks` | `get_squawk_context` |
| What have newsletters said about X? | `list_articles` | `get_article_bullets`, `get_article_detail` on selected IDs, `search_article_bullets` |
| How far is a price from its average? Is this a big move? | A bundled recipe (`zscore`, `move-adr`): see [Python recipes](python-client.md) | `query_candles` or `query_rates` (history) for `zscore`, `query_volatility` (detail) for `move-adr` |
| Need a custom cross-service statistic? | Client Code Mode with bounded reads, parallel tool calls, or native multi-item reads on serial clients | Join compatible observations in the client |
