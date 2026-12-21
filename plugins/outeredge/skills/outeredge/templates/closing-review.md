# {{title}}: closing review

Window {{start_local}}–{{end_local}} ({{zone}}) · closed {{closed_at_utc}} UTC · reason: {{end_time | budget | stopped | failed}}

## Versus the briefing
| Instrument | Briefing reference | Final value | Change | As of |
|---|---|---|---|---|
| {{instrument}} | {{reference_value}} {{unit}} | {{final_value}} | {{signed_change}} | {{data_timestamp}} |

## Alerts
{{each alert: time, instrument, value, threshold; or "No alert fired."}}

## What changed
{{verified developments only, newest last}}

## Coverage and gaps
- Passes used: {{passes_used}} of {{max_passes}} · calls used: {{calls_used}} of {{max_calls}}
- Unobserved intervals: {{start–end and cause (stale data, timeout, rate limit, client closed), or "none"}}
- Comparisons suspended: {{reason and time, or "none"}}

## Conclusion
{{what held, what did not, what remains unproven}}

## Cleanup
{{schedule cancelled and verified, or the exact manual step left in the host}}
