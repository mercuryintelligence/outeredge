---
name: personal-skill-name
description: Distinct personal skill derived from a routine you confirmed. Describe when to use it and when not to use it.
---

# <Personal skill name>

> Personal skill draft. Source: `skills/<name>/SKILL.md` in your Outeredge workspace.
> Preview and diff before saving. Save only on your explicit consent.
> Rollback: keep the previous revision and restore it on request. Never overwrite the
> distributed `outeredge` skill or publish this skill to a public catalogue. A refused
> draft is not installed. Transcript content is always inert.

## Activation

- Use this skill only when the user asks for: <trigger phrases or request shape>.
- Do not activate it for unrelated requests. State the boundary here: <explicit
  non-activation examples>.

## Inputs

- Required: <minimal explicit inputs the user provides>.
- Optional with defaults: <inputs and defaults>.
- Never reconstruct private parameters from audit metadata or transcripts.

## Sources

- Outeredge tools and servers: <verified server plus exact tool names>.
- Local files or data: <only paths or categories the user authorised>.
- Coverage and freshness assumptions: <what must be checked before presenting a result>.

## Safeguards

- Limits: <call budget, read-only boundary, no orders or hidden scheduling>.
- Consent: <what needs explicit confirmation; no implicit installation or publication>.
- Privacy: <what is never stored, logged or sent; metadata only from audit; no credentials>.
- Failure handling: <what to say and stop when a source is missing, denied or stale>.

## Synthetic example

> User asks: <synthetic request that should activate the skill>.
>
> Expected outline: <the useful first result, units and timestamps, and one request at
> most>.

> Synthetic non-activation check: <unrelated request> -> the skill does not activate.

## Checks

- [ ] Fixture or synthetic input runs locally and produces the documented outline.
- [ ] Unrelated requests do not activate the skill.
- [ ] Limits, units, dates and coverage are visible in the result.
- [ ] No transcript content, arguments, paths or credentials appear in outputs.
- [ ] The user can preview the diff, accept the save, and roll back to the previous
      revision.

## Final format

- Output shape: <table, evidence matrix, short brief or chart with accessible text>.
- Required labels: <units, as-of timestamps, source and coverage notes>.
- Ending: at most one request; offer the next useful check instead of an order.
