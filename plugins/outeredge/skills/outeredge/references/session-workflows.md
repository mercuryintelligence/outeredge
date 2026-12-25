# Assisted sessions: commands, templates, cadence and state

Load this when the user asks to be assisted through a session, describes ongoing work, or asks for a goal or a repeated check. Visuals follow [artifacts](artifacts.md).

## When to propose a command

End the first briefing with **one** proposal, complete and ready to paste, for example: "Do you want me to follow ES until 17:00 Rome time and update this panel only when something relevant changes? To activate it, paste the command below." For an extended research task, propose a verifiable goal only if it helps the work continue. Never interrupt research the user already asked for in order to restart it as a slash command. Never offer an expired command.

| Intent | Choice | Constraint |
|---|---|---|
| Finish a research task | `/goal` when the client has it | Deliverable, proof of completeness, limits, exit with documented gaps |
| Re-check at a fixed cadence | `/loop` or the host's native scheduler | Interval, end time, budget, alert criteria, cancellation |
| Adapt checks to events | A goal plus a real wait or monitor mechanism | The goal sets the strategy; timers, subscriptions or the scheduler decide the wake-ups |
| Client without these features | A prompt for one single update | No promise of continuous assistance or future notification |

Rules:

- Proposing starts nothing. The command the user pastes activates only what it describes.
- Before choosing the syntax, check the client and its version: [Claude Code scheduled tasks](https://code.claude.com/docs/en/scheduled-tasks), [Claude Code goals](https://code.claude.com/docs/en/goal), [Codex goals](https://developers.openai.com/cookbook/examples/codex/using_goals_in_codex).
- A goal can end on error, blockage or a limit. It does not guarantee deep research, background continuity or a sampling rate.
- If two activations are needed, list them separately.
- A notification outside the chat, or a routine that outlives the session, needs an explicit choice of channel and duration.

## Templates

Fill every placeholder with the values of the current briefing (dates, codes, thresholds, ceilings, zone). State the maximum cost in calls even when the money cost is unknown. Show only the one proposal that fits, whole and pasteable, in the user's language.

**Research goal**

```text
/goal Study {{question}} over the last {{n}} available sessions. Separate {{distinction}}. Align dates and document coverage, expiries, units and roll. Test one alternative explanation. Deliver a chart of {{series_and_unit}}, an evidence table with gaps, sources and a falsifiable conclusion. At most {{max_reads}} reads in {{max_minutes}} minutes. If a series is missing or the budget runs out, close with the partial result and what remains unproven. No orders.
```

**Fixed-cadence loop**, for a host that supports this syntax and cancellation

```text
/loop {{interval}} Follow {{instrument}} on {{date}} from {{start_local}} until {{end_local}} exclusive, {{zone}}. Before every read, check the time and the budget. Compare the latest updated price with the briefing reference. Update the panel and alert me in chat when the absolute move first reaches or exceeds {{threshold_percent}}. Alert again only after it returns inside and crosses again at least {{cooldown}} later. With stale data, suspend the comparison and report the problem once. At most {{max_passes}} passes, {{reads_per_pass}} reads per pass and {{max_calls}} reads in total including retries. Cancel the repetition at the end of the window, on stop, or when the budget is spent. Close with a summary. No orders.
```

**Adaptive goal**, conditional on the host's capabilities

```text
/goal On {{date}}, {{start_local}}–{{end_local}} {{zone}}, keep the {{instruments}} briefing up to date. First check whether you can wait between checks and stop them. If you can, use a single session monitor in chat until {{end_local}}, checks at least {{min_interval}} apart and {{max_calls}} reads in total. If {{instrument}} moves at least {{threshold_percent}} from the briefing, check {{related_instrument}} and the relevant calendar before interpreting. Show only new, verified developments. Never repeat the same alert. Close on stop, expiry or budget with a final comparison. If you cannot schedule wake-ups, do one check, state the limit and end. No orders.
```

**No scheduler**: "Update the {{instruments}} briefing once. Compare the verified data with the last pass, show the differences in the same view and say when the next useful check would be. Then stop."

## Cadence

Follow the [Outeredge workflows guide](https://docs.outeredge.sh/docs/platform-workflows). For a market briefing start from the Rolling Context, then run targeted searches on the themes. Ask for the last five minutes of squawks only when a snapshot of the flow is needed. The first briefing fixes references, times and units; later passes fetch only what can have changed.

| Surface | Indicative cadence in the guide | Client rule |
|---|---|---|
| Prices, volatility, regime, Rolling Context | About 5 minutes | Main loop every 5–10 minutes within availability and limits |
| Correlations | Hourly | Compare at the new update |
| Options | Settlement updates, three per weekday per the guide | Check the reference date and state; do not present as intraday ticks |
| Economic calendar | Around the release | Separate expected, published and revised |
| Public finance | The series' own calendar | Use the next available window |
| Secondary themes | Propose every 30–60 minutes | Only if useful and inside the budget |

Returned metadata and the real windows beat this table. If `get_squawk_context` exposes `brief_generated_at`, `last_checked_at` and `analysis_checked_at`, keep summary generation, producer check and client read apart: a recent check does not make the text new. A frequent chart refresh is no reason to query the server. Never busy-wait.

## State: `monitoring.json`

The state follows [monitoring.v1](../schemas/monitoring.v1.json). Without consent to persist, keep the same state in the session only; the evaluator below never writes it.

### Running the evaluator

`<skill folder>/scripts/session/monitor.py` is pure: the caller owns the clock, the reads and the timers; it reads nothing, writes nothing and schedules nothing. Run it with the interpreter that exists on the system, one verb as the only argument and one JSON object on stdin. Never put values on the command line. With a shell tool, use a quoted heredoc:

```sh
python3 "<skill folder>/scripts/session/monitor.py" evaluate <<'JSON'
{"state": {…monitoring.json…}, "now": "2026-12-22T15:05:00Z",
 "observation": {"value": 5020.0, "as_of": "2026-12-22T15:04:30Z", "id": "q-1", "contract": "ESH27", "calls": 1}}
JSON
```

| Verb | Stdin JSON | Result |
|---|---|---|
| `window` | `{"zone", "date", "start", "end"}` (`end` may be `24:00`) | `{"start_utc", "end_exclusive_utc"}` |
| `activate` | `{"state", "now"}` | `{"state", "alerts"}`, `proposed → active` |
| `may-read` | `{"state", "now", "planned_calls"}` | `{"allowed", "reason"}` |
| `evaluate` | `{"state", "now", "observation"}` (`observation` omitted for a tick without a read) | `{"state", "alerts"}` |
| `pause`, `resume`, `stop` | `{"state"}` (`resume` also `now`; `stop` optional `reason`) | `{"state", "alerts"}` |

`observation` is `{"value", "as_of", "id", "contract", "trade_date", "complete", "calls", "error", "retry_after_seconds"}`; `calls` is the number of reads the pass made, retries included (default 1). Output is one JSON object on stdout. Invalid input (bad JSON, missing key, unknown zone or missing tz data, a time that does not exist or is ambiguous, a malformed timestamp, a corrupt state object or a non-numeric value) returns `{"error": {"code": "invalid_input", "message"}}` with exit `2`; success is exit `0`. Alert codes: `threshold_crossed`, `comparison_suspended`, `read_refused`, `clock_skew`, `closed`.

**Clock skew.** A reading whose timestamp is up to `CLOCK_SKEW_TOLERANCE_SECONDS` (60) ahead of the local clock is accepted: its timestamp is clamped to now for the checkpoint (the original is kept as `source_as_of`) and one informational `clock_skew` alert is raised per monitor. A timestamp more than 60 seconds ahead suspends the comparison as `future_data` and never becomes the checkpoint.

Call `may-read` with the reads the pass plans **before** making them, and read only when `allowed` is true. The evaluator never charges past `max_calls`: a pass that would overshoot is refused with a `read_refused` alert and charged nothing.

If Python is unavailable or the helper cannot run, say so and apply the same rules yourself in the chat, with the same state fields, and keep the state in the session only.

States: `proposed → active → paused | stopped | expired | failed`.

- `proposed → active` only when the client confirmed the registration. A proposal or a file on disk does not prove a monitor is running. Show the end time and the host's real cancellation method.
- `active → paused` by the user or the host; resume only while the window and the budget are still valid, otherwise it expires.
- `expired`: end time reached or budget spent (`closed_reason` says which). `stopped`: the user stopped it. `failed`: unrecoverable error.

## Rules

- **Window.** Resolve the zone with that day's rules, including daylight-saving changes. A time that does not exist or is ambiguous is asked about, never guessed. End is exclusive.
- **Threshold.** Compare the absolute move from the briefing reference; reaching the threshold exactly fires (reference 5000, move 20 points, 0.40%). One alert until the move returns inside; a new alert needs a fresh crossing at least `cooldown_seconds` after the previous one.
- **Suspend, don't fake.** A missing, null, non-numeric, non-finite, stale, future-dated (more than 60 seconds ahead of the clock), out-of-order or incomplete reading, a failed read, a changed contract, or a new trade date suspends the comparison: one notice, no crossing invented across the gap. Re-establish the reference at a session change.
- **Checkpoint.** Per source keep the last verified timestamp, stable id and cursor. Advance only after the result is processed, never past a gap. Handle revisions, page spill-over and duplicates: a replay with the same id and timestamp is ignored (the first value wins), so a revision carries a new id or a newer timestamp. Keep "last checked" apart from the date of the data.
- **Limits.** One owner per monitor, no overlapping passes. Check stop, end time and budget before every attempt, retries included (`may-read` with the planned reads). Respect `Retry-After`; if the next attempt falls past the end, close. Once a limit is reached, make no further read.
- **Closing.** Cancel the real schedule, verify it, and say what manual cancellation is left in the host. Close with the [closing review](../templates/closing-review.md). Never restart from an old file after a restart. If the client was closed without a callback, state the unobserved interval at the next visit.
- **Quiet passes.** With no news, update the status in place and do not rewrite the analysis. Alerts and summaries are informational; never place or suggest an order execution.
- Briefings use the [briefing template](../templates/briefing.md).
