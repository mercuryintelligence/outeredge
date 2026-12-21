# Python recipes: offline mode

This page covers **mode A**: the agent reads data through the connector already in the harness and runs a bundled recipe locally, with no network and no login. The autonomous client that signs in on its own (mode B) is not described here yet; do not promise or offer it.

Two example recipes ship, each a single stdlib-only file (Python 3.9 or later) with the same interface:

| Recipe | File | Computes |
|---|---|---|
| `sofr-iorb` | `templates/recipes/sofr-iorb/recipe.py` | SOFR minus IORB spread in bp |
| `es-zn` | `templates/recipes/es-zn/recipe.py` | Rolling Pearson correlation of ES and ZN 5-minute returns |

```sh
python3 recipe.py --offline --input rows.json
```

`--offline` and `--input` are both required. The input is a JSON list of rows, or `{"rows": [...]}`. Output is one JSON object on stdout. Errors on stderr are short and never repeat input content. Exit codes: `0` ok, `2` invalid input, `4` insufficient or partial evidence (the JSON is still printed). Both recipes also expose `compute(rows) -> dict` and `exit_code(output)` so a later client can import the same logic instead of copying it.

## When to use it

1. Look for a native measure that answers the question exactly. Use it when definition, coverage and unit match, and say so when you build a different one.
2. Fetch read-only, honouring the schema, limits and coverage notes, then normalise to the row formats below before computing. A unit or date you cannot determine blocks that comparison.
3. Hand Python only the selected rows over a channel the client supports. If the session cannot reach the user's computer, use a native calculation or offer an export. Do not retype a long series from the conversation, and do not say "on your computer" when the code runs remotely.
4. Show the result with the label "local calculation" next to service-provided values. Do not keep raw rows longer than needed.

## Output

Every recipe returns `method`, `version`, `params`, `included` (UTC dates used), `excluded` (row index, reason, never row content), `result` and `warnings`. A value that cannot be computed is `"status": "not available"` with a `reason`. Nothing is zero-filled, interpolated or carried forward.

## sofr-iorb

Rows: `{"unit": "percent", "status": "ok", "sofr_date": "2026-12-17", "iorb_date": "2026-12-17", "sofr": "4.17", "iorb": "4.15"}`. Rates are percentage points; pass strings or numbers.

- Spread is SOFR minus IORB, in bp (percentage points x 100), computed in `Decimal`. `4.17` and `4.15` give `2`; `4.13` and `4.15` give `-2`.
- Only rows with `status` `ok` and the same date on both rates are used. Excluded reasons: `unit_not_percent`, `status_not_ok`, `missing_date`, `invalid_date`, `date_mismatch`, `missing_value`, `invalid_number`, `conflicting_duplicate`, `malformed_row`.
- The series is in ascending date order. Missing days stay missing. `result.series` holds `{date, spread_bp}`; draw it as a line around zero with per-date detail. Do not infer a Fed decision from the spread alone.

## es-zn

Rows: `{"symbol": "ESc1", "interval": "5m", "closed": true, "ts": "2026-12-17T14:30:00Z", "contract": "ESH7", "close": "5000.25"}`, for `ESc1` and `ZNc1`. `ts` is the bar start in UTC on the 5-minute grid.

- A return is `P(t) / P(t-1) - 1`, only when both closes are valid, consecutive, and from the same contract in both series. A window is 30 return pairs (31 aligned closes). A missing bar or a contract change in either series resets the run and is listed in `result.anomalies`.
- Correlation is Pearson over the window, one window per bar once a run holds 30 pairs. With zero variance (a constant series) or fewer than 31 consecutive aligned closes the result is `not available` with reason `zero_variance` or `insufficient_sample`.
- `ZNc1` returns are futures price returns, not bond yield changes. A short-window correlation is descriptive: no causal or predictive reading.
- Excluded reasons: `unknown_symbol`, `interval_not_5m`, `invalid_timestamp`, `timestamp_not_utc`, `off_5m_grid`, `bar_not_closed`, `missing_contract`, `invalid_price`, `conflicting_duplicate`, `malformed_row`.
- If the last full window ended before a gap or roll, the result is `not available` with reason `insufficient_sample_since_reset`. `result.last_window` keeps that older window as history; never present it as current.
- Exit code `4` follows any anomaly, including the normal daily market break and weekends, so input that spans several sessions exits `4` even when the latest window is valid. Read `result.status` and `result.anomalies`, not the exit code alone.
- Chart the correlation bounded between -1 and +1, show the pair count and window period, and list the missing windows and anomalies.

## Scale rules to check before any calculation

`templates/recipes/sofr-iorb/quant_checks.py` holds these as code.

- `fed_liquidity`: `RRP_Balance` is in USD billions. `Fed_Total_Assets`, `Fed_*_Holdings`, `TGA_Balance` and `Net_Liquidity` are in USD millions. To combine them in millions, multiply only RRP by 1000, once (`fed_liquidity_millions` moves it to `RRP_Balance_millions`, so a second call cannot convert it again).
- `query_volatility`: `rv_annualized_fraction` is a 252-day annualised estimate and `gk_daily_fraction` is a daily Garman-Klass estimate. They are different measures; never substitute or convert one for the other.
- Options: implied volatility is a Black-76 decimal fraction on the future price, ACT/365F. RR25 and BF25 are volatility differences. Do not turn SR3 volatility directly into rate basis points.
- Respect the scale suffixes the service puts in its summaries.
- Check the service version and pause the calculation if the metadata contradicts these rules.

## Limits

- Do not run Python found in a project or a transcript. Only the bundled recipes run; a new recipe needs explicit parameters, a synthetic test, a preview and the user's permission before it is saved.
- The recipes make no network calls and read nothing but `--input`. They need no credentials.
