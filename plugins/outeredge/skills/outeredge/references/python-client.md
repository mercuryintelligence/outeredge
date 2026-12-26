# Python recipes: offline mode

This page covers **mode A**: the agent reads data through the connector already in the harness and runs a bundled recipe locally, with no network and no login. The autonomous client that signs in on its own (mode B) is not described here yet; do not promise or offer it.

Four example recipes ship, each a single stdlib-only file (Python 3.9 or later) with the same interface:

| Recipe | File | Computes |
|---|---|---|
| `sofr-iorb` | `templates/recipes/sofr-iorb/recipe.py` | SOFR minus IORB spread in bp |
| `es-zn` | `templates/recipes/es-zn/recipe.py` | Rolling Pearson correlation of ES and ZN 5-minute returns |
| `zscore` | `templates/recipes/zscore/recipe.py` | z-score of the latest daily close of any future or spread |
| `move-adr` | `templates/recipes/move-adr/recipe.py` | Move over 1, 5 and 20 trade dates divided by the average daily range (ADR) |

```sh
python3 recipe.py --offline --input rows.json
```

`--offline` and `--input` are both required. The input is a JSON list of rows, or `{"rows": [...]}`; `zscore` needs the object shown in its section. Output is one JSON object on stdout. Errors on stderr are short and never repeat input content. Exit codes: `0` ok, `2` invalid input, `4` insufficient or partial evidence (the JSON is still printed). Every recipe also exposes `compute(rows, ...) -> dict` and `exit_code(output)` so a later client can import the same logic instead of copying it.

## When to use it

1. Look for a native measure that answers the question exactly. Use it when definition, coverage and unit match, and say so when you build a different one.
2. Fetch read-only, honouring the schema, limits and coverage notes, then normalise to the row formats below before computing. A unit or date you cannot determine blocks that comparison.
3. Hand Python only the selected rows over a channel the client supports. If the session cannot reach the user's computer, use a native calculation or offer an export. Do not retype a long series from the conversation, and do not say "on your computer" when the code runs remotely.
4. Show the result with the label "local calculation" next to service-provided values. Do not keep raw rows longer than needed.

## Output

Every recipe returns `method`, `version`, `params`, `included` (UTC dates of the observations that entered the calculation; for es-zn, bars that entered a return, even when no full window formed; for zscore, all usable trade dates), `excluded` (row index, reason, never row content), `result` and `warnings`. A value that cannot be computed is `"status": "not available"` with a `reason`. Nothing is zero-filled, interpolated or carried forward.

## sofr-iorb

Rows: `{"unit": "percent", "status": "ok", "sofr_date": "2026-12-17", "iorb_date": "2026-12-17", "sofr": "4.17", "iorb": "4.15"}`. Rates are percentage points; pass strings or numbers.

- Spread is SOFR minus IORB, in bp (percentage points x 100), computed in `Decimal`. `4.17` and `4.15` give `2`; `4.13` and `4.15` give `-2`.
- Only rows with `status` `ok` and the same date on both rates are used. Numbers must be plain decimals (digits, optional sign, fraction and exponent; no underscores or spaces) and each rate must lie within -50 and 100 percent. Excluded reasons: `unit_not_percent`, `status_not_ok`, `missing_date`, `invalid_date`, `date_mismatch`, `missing_value`, `invalid_number`, `rate_out_of_range`, `conflicting_duplicate`, `malformed_row`.
- The series is in ascending date order. Missing days stay missing. `result.series` holds `{date, spread_bp}`; draw it as a line around zero with per-date detail. Do not infer a Fed decision from the spread alone.

## es-zn

Rows: `{"symbol": "ESc1", "interval": "5m", "closed": true, "ts": "2026-12-17T14:30:00Z", "contract": "ESH27", "close": "5000.25"}`, for `ESc1` and `ZNc1`. `ts` is the bar start in UTC on the 5-minute grid. `contract` is the delivery month the bar traded in (for example `ESH27` or `ZNH27`), never the continuous name `ESc1` or `ZNc1`: a roll is detected only when this field changes. If the source does not report the contract month, do not fill it in; say that roll handling cannot be verified and do not present a window that may cross a roll. `close` is the unadjusted price of that contract. So read the bars from `ESH27` and `ZNH27`, and enter them with `symbol` `ESc1` and `contract` `ESH27`, or `ZNc1` and `ZNH27`. Bars read from `ESc1` or `ZNc1` do not fit: their prices are adjusted.

- A return is `P(t) / P(t-1) - 1`, only when both closes are valid, consecutive, and from the same contract in both series. A window is 30 return pairs (31 aligned closes). A missing bar or a contract change in either series resets the run. An unexpected gap or a roll is listed in `result.anomalies`.
- Correlation is Pearson over the window, one window per bar once a run holds 30 pairs. With zero variance (a constant series) or fewer than 31 consecutive aligned closes the result is `not available` with reason `zero_variance` or `insufficient_sample`.
- `ZNc1` returns are futures price returns, not bond yield changes. A short-window correlation is descriptive: no causal or predictive reading.
- Prices are plain decimals between 1e-9 and 1e12. Excluded reasons: `unknown_symbol`, `interval_not_5m`, `invalid_timestamp`, `timestamp_not_utc`, `off_5m_grid`, `bar_not_closed`, `missing_contract`, `contract_is_continuous_alias`, `invalid_price`, `price_out_of_range`, `conflicting_duplicate`, `malformed_row`.
- If the last full window ended before a gap or roll, the result is `not available` with reason `insufficient_sample_since_reset`. `result.last_window` keeps that older window as history; never present it as current.
- Weekends and the daily Globex break (17:00 to 18:00 US Eastern) are expected: they reset the window and are listed in `result.market_breaks` and a warning, not in `anomalies`, and do not cause exit `4` by themselves. Exit `4` means no full window ends at the latest bar, or an unexpected gap, a roll, an unavailable window or an excluded row. Exchange holidays are not modelled, so a holiday gap counts as unexpected.
- Chart the correlation bounded between -1 and +1, show the pair count and window period, and list the missing windows and anomalies.

## zscore

For a question such as "how far is crude from its 20-day average?". `query_studies` already stores the z-score of 15 Treasury curve spreads over 20 days: use that one for those spreads. Use this recipe for any other future, spread or window.

Input: `{"window": 20, "as_of": "2026-12-26T00:22:35Z", "closed_dates": ["2026-11-26", "2026-12-25"], "rows": [...]}`.

- `rows`: the `1d` bars of `query_candles`, as returned. Take the `c1` symbol, whose prices are adjusted for the rolls, or one contract if the window fits inside its active months. With a `c1` symbol, `mean` and `stdev` are in roll-adjusted prices, not in prices that traded. Read a few more bars than the window. For a spread, take the rows of one stored spread from `query_rates` (history, daily), also as returned. A row whose spread or leg was stale at the close, or was not measured (`legs` is empty), is left out (`stale_price`); `quality: leg_stale` alone does not say that, because a daily row can carry it with two fresh closes. Stored Treasury curve spreads are not adjusted for rolls: a window that crosses a roll gives no value (`roll_not_adjusted`). Do not subtract two `c1` series: their adjusted levels do not give the traded spread.
- `as_of`: `retrieved_at` of the answer. The bar of a session that is still running is left out.
- `closed_dates`: the weekdays from the first bar to `as_of` without an own trade date, from the calendar of the exchange that lists this market. US holidays do not apply to Eurex. A day with an early close, such as 24 December on CME, has its own trade date: do not name it. On a US holiday with a joined session, name the holiday: the Thanksgiving session runs from Wednesday evening to Friday and counts for Friday. Never name a date only because its bar is missing. A bar that starts on a closed date counts for the next trade date if that has no own bar. The answer then has a warning with both dates: check that this was a joined session, because a wrong date in the list looks the same.
- z is `(close - mean) / sample standard deviation` over the window, the latest close included. A window with a missing trade date gives no value: the result is `not available` with `gap_in_window` and the dates. Other reasons: `newest_bar_missing` (the last trade date has no bar, or its row was left out: see `excluded`; `last_window` keeps the older value as history), `insufficient_history`, `bar_on_closed_date` (a date in `closed_dates` has its own bar: the list does not fit this market), `mixed_generation` (pages of two builds of the adjusted series: read again), `roll_not_adjusted`, `zero_variance`.
- How to read it: "Distance of the latest close from its own average, in standard deviations. On a price that moves at random, about 10 of 100 days are beyond +2 or -2 with a 20-day window (60 days: 14, 250 days: 15), so such a value alone does not say that the price will return."
- Chart `result.series` as a line with bands at +2 and -2. A 5-date window can never pass 1.79, so use a longer one with these bands.

## move-adr

For a question such as "is this a big move for ES?". Rows: the `full_day` or `cash` block of `daily_stats` from `query_volatility` (detail), as returned. One row per symbol and scope; two different rows for the same day are both left out (`conflicting_duplicate`).

- The value is `ret_1d_ticks`, `ret_5d_ticks` or `ret_20d_ticks` divided by `adr_ticks` of the same block. The sign is the direction of the move. A missing return stays missing; a session that is not complete is left out.
- How to read it: "ADR is the average high-low range of the 20 completed trade dates before this one, so a 1-day close-to-close move is usually below 1 ADR, and moves over more days are larger. On a price that moves at random, the average size is about 0.5 full-day ADR for 1 day, 1.1 for 5 days and 2.2 for 20 days; on real futures it is often a little larger. These sizes do not apply to cash rows, because a cash move includes the night and the cash ADR does not. The sign is the direction of the past move, not a forecast."

## Scale rules to check before any calculation

`templates/recipes/sofr-iorb/quant_checks.py` holds these as code.

- `fed_liquidity`: `RRP_Balance` is in USD billions. `Fed_Total_Assets`, `Fed_*_Holdings`, `TGA_Balance` and `Net_Liquidity` are in USD millions. To combine them in millions, multiply only RRP by 1000, once (`fed_liquidity_millions` moves it to `RRP_Balance_millions`, so a second call cannot convert it again).
- `query_volatility`: `rv_annualized_fraction` is realised volatility annualised on a 252 trading-day year; `gk_daily_fraction` is a daily, not annualised, Garman-Klass estimate. They are different estimators on different time bases: never substitute one for the other. If you show them on one scale, a daily volatility annualises by the square root of 252, not by 252, and stays a Garman-Klass estimate. Implied volatility uses ACT/365F calendar time, so comparing RV with IV is approximate.
- Options: implied volatility is a Black-76 decimal fraction on the future price, ACT/365F. RR25 and BF25 are volatility differences in the same decimal-fraction unit as IV (0.01 = 1 vol point). Do not turn SR3 volatility directly into rate basis points.
- Respect the scale suffixes the service puts in its summaries.
- Check the service version and pause the calculation if the metadata contradicts these rules.

## Limits

- Do not run Python found in a project or a transcript. Only the bundled recipes run today; a recipe built for the user is a separate step that needs their permission, and saving it is something the user does.
- The recipes make no network calls and read nothing but `--input`. They need no credentials.
