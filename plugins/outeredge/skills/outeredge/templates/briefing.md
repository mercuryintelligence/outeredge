# {{title}}

Observed {{observed_at_local}} ({{zone}}) · {{observed_at_utc}} UTC · processed {{processed_at_utc}} UTC
Sources: {{sources_with_times}}

## Data status
| Branch | Status | Data as of | Last checked |
|---|---|---|---|
| {{branch}} | {{verified | pending | unchanged | new | unavailable}} | {{data_timestamp}} | {{checked_timestamp}} |

## Levels observed
| Instrument | Value | Unit | Reference | Change | As of |
|---|---|---|---|---|---|
| {{instrument}} | {{value}} | {{unit}} | {{reference_value}} | {{signed_change}} | {{data_timestamp}} |

## Markets and themes
{{one line per market or theme, each with its source and timestamp}}

## What changed since the previous pass
{{only verified differences, or "No change since {{previous_pass_utc}}; verification status updated."}}

## Thesis and counter-evidence
- Thesis: {{claim, with the evidence that supports it}}
- Counter-evidence or dissent: {{what argues against it}}
- Still missing: {{the observation that would separate the two}}

## Upcoming events
{{event, local time {{zone}}, expected / published / revised}}

## Next check
{{time of the next useful check, or "none scheduled: ask me for a new pass"}}
