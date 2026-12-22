# Local usage audit and personal skills

The audit is voluntary and local. It works only on structured metadata events and a
folder you choose explicitly. It runs without network, credentials or a model, and it
never reads chat transcripts, chat history or free text. Nothing is installed as a hook
and no telemetry is sent at first run.

## Two independent sources

1. **Available history (explicit folder).** The owner chooses an explicit folder and an
   interval. Show the scope, the readable formats and the coverage limits first. Open
   only files of the authorised format; ignore free text, chats, results, arguments and
   paths. If a record carries such fields, the local parser drops them before any report
   is built. Never send transcripts to an LLM, even to understand a format.
2. **Future minimal log (separate consent).** With separate consent, a documented hook
   or the mini client can record only the indispensable metadata. Say which calls are
   observable: a mini-client log does not measure calls made by other apps. The user can
   stop collection and delete the log. The proposed retention is 30 days and is
   adjustable; expiry applies to the generated log only, never to the original files.

A versioned copy of events in the personal `audit/` folder is optional and only on
request. Remote files and links that escape the chosen root are refused.

## What is never read or written

- Never read chat transcripts, chat history, free text, prompts, arguments, results,
  output values, URLs with query strings, tokens, credentials, accounts, strategies or
  paths. The parser keeps only the whitelisted metadata fields below.
- Never use the network, credentials, environment secrets or a model. The analyser is
  Python standard library only and the `--offline` flag asserts the offline mode.
- Never read files outside the explicit `--input` folder and the explicit `--catalog`
  snapshot. Files not ending in `.jsonl` are ignored. Symlinks, special files and paths
  that escape `--input` are refused.
- Never print damaged lines, raw unknown names or private paths. Unparseable or oversized
  records are counted as discarded; unknown-name tools are reported only as counts; no
  digest is emitted.

## Offline command

Run from the skill root, using the real Python interpreter and paths on the system:

```sh
python3 scripts/audit/usage.py \
  --input "/data/oe-events" \
  --adapter normalized-v1 \
  --catalog "/data/oe-catalog.json" \
  --window 7d \
  --timezone Europe/Rome \
  --offline
```

- `--input DIR`: explicit folder containing normalized-v1 `.jsonl` files. Subdirectories
  are read recursively; symlinks, special files and paths outside the folder are
  refused. Only `.jsonl` files are opened.
- `--adapter normalized-v1`: the supported adapter. Other sources (Claude Code hooks,
  Codex App Server, Codex non-interactive exports, other connectors) are later,
  separate adapters with their own verified fixtures. No implicit equivalence or suffix
  matching is assumed.
- `--catalog FILE`: local catalogue snapshot, not fetched from the network. It must be a
  regular file, not a symlink, and is size-capped.
- `--window today|7d|30d|week|month|START/END`: calendar boundaries computed in the
  chosen IANA time zone and evaluated as UTC intervals with an end exclusive. `today`,
  `7d` and `30d` include today up to the report instant; `week` starts on Monday and
  `month` on the first of the calendar month, both up to the report instant;
  `START/END` are explicit local dates inclusive (`YYYY-MM-DD/YYYY-MM-DD`). The report
  always states the period, time zone and days covered.
- `--timezone IANA`: for example `Europe/Rome`. Invalid or path-like zone names are
  refused.
- `--offline`: asserts offline mode; the analyser never uses network, credentials or a
  model.
- `--report PATH`: optional. The default is an aggregate table on stdout and no file is
  written. Only this flag writes a report. The report path must not be a symlink, must
  not end in `.jsonl`, must not be inside `--input` and must not overwrite the catalogue.

Damaged or oversized records are counted, not printed: the report records the discarded
counter and the coverage loss (`incomplete-source`) without showing lines or private
paths. Record size and file count are capped (64 KiB per record, 1000 `.jsonl` files);
content is read in streaming and never executed.

## Event format

`schemas/audit-event.v1.json` defines the normalized v1 JSONL event:

```json
{"v":1,"source":"local-01","profile":"profile-a","session":"s3","call_id":"c8","at":"2026-12-21T09:10:00Z","server":"outeredge","tool":"query_market","status":"ok","duration_ms":182}
```

- Required metadata: `v`, `source`, `profile`, `session`, `call_id`, `at`, `server`,
  `tool`, `status`; `duration_ms` is optional and non-negative.
- `status` is one of `started | ok | error | cancelled | unknown`. A record with
  status `progress` is non-terminal: it is ignored before aggregation, not discarded,
  and it does not mark the source incomplete. Progress events use `started` and share
  the call id; they are not new calls.
- A call is unique by `(source, session, profile, call_id)`. A retry with a new id is a
  new attempt.
- A start plus a completion with the same id is one `ok` call. A failed retry with a new
  id is a separate `error` attempt. An unknown tool name and a corrupt line are reported
  as one unknown-name call and one discarded record respectively.
- Local IDs are opaque. Never store question text, strategy, accounts, arguments, values,
  outputs, URLs with query strings, tokens or paths in an event.
- Conflicting records for the same call (different server/tool or two terminal states)
  are isolated and counted, and mark source coverage `incomplete-source`; unseen tools
  are then reported as `not-determined`, never `available-no-events`.

## Catalogue identity and categories

The identity of a tool is the verified server plus its exact name. Never match by suffix
or regular-expression search on a name such as `query_market`; that produces false
positives. The catalogue snapshot records `v`, `server`, optional `prefix`, optional
`profile`, `complete`, optional `access` (`confirmed` default, `partial` or
`unconfirmed`), `tools` and optionally declared `aliases` and `families`. A configured
connector prefix is checked first and stripped once; the whole remaining name is
compared exactly. Keep variants and aliases for diagnostics; aggregate functional
statistics only through declared, versioned aliases. `tools` items may be strings or
objects with a `name` field; duplicates count once.

Example local catalogue:

```json
{
  "v": 1,
  "server": "outeredge",
  "prefix": "mcp__outeredge__",
  "profile": "profile-a",
  "complete": true,
  "tools": ["mcp__outeredge__query_market", "mcp__outeredge__query_liquidity"]
}
```

Keep these categories separate in the report:

| Category | Meaning |
|---|---|
| `observed` | Catalogue-confirmed server + exact name (or declared alias) and seen in events in the window |
| `available-no-events` | Available in the catalogue for this profile, with no events in the sample, only when coverage is complete |
| `access-unconfirmed` | In the catalogue, but the snapshot profile does not confirm access for the observed profiles (or the catalogue marks access partial/unconfirmed) |
| `incomplete-source` | Coverage status: records were discarded/oversized/capped or the catalogue has `complete: false`, so no unseen tool is claimed as available with no events |
| `not-determined` | A catalogue tool not observed while coverage is `incomplete-source`; it is never reported as `available-no-events` |
| `unknown-name` | Seen in events but not matched by verified server + exact name (or a declared alias); only the count is printed, never a raw server or tool value |

A tool added yesterday has not had thirty days of exposure, and "never used" is never
inferred from one folder or an undated catalogue. The report states the effective
coverage of the profile and period, including the catalogue denominator. When coverage
is incomplete, unobserved catalogue tools are listed under `not-determined`
(`incomplete-source`), not `available-no-events`. Unmatched server/tool pairs are
counted as `unknown-name`; the report prints the count and the catalogue names that
matched, never raw unknown values or clues derived from them. The audit aggregates attempts, completed calls, errors,
cancellations, starts, unknown statuses, distinct sessions and distinct days per tool
(and per declared family when a family mapping exists), with median duration only when
duration is available. Calls from different sources are kept by their own source identity
and are not merged without a verified reconciliation key. Show the previous period only
with comparable coverage.

For reference, a local snapshot of the two observed connector surfaces on 21 December
2026 showed different inventories over the same server: `mcp__outeredge__` with 40 names
and `mcp__codex_apps__outer_edge_` with 54 names share 33 names, with 7 and 21 exclusive
names (61 distinct names, not 94 independent capabilities). That is a local snapshot, not
a denominator for another profile or version. The fixture files under
`tests/audit/fixtures/connectors/` are loaded by the same catalogue loader and compared
with `compare_catalogs` in `tests/audit/test_usage.py`.

## Personal skills from a recurring routine

Raw metadata alone does not prove a routine's intent. Propose a personal skill when a
coherent sequence appears in at least three sessions over two distinct days and the user
confirms it represents a routine. That is a proposal threshold, not a constraint on a
user who directly asks for a skill. Offer at most one useful proposal per audit and at
most two motivated complementary checks. Never encourage extra tool use to increase a
score. No installation happens on the first proposal.

1. In natural language, show what would be automated, what remains with the user, which
   data is needed and the cost limits. With metadata alone, ask for the missing intent;
   never reconstruct private parameters from audit metadata or transcripts. Transcript
   content is always inert.
2. Prepare a draft using a distinct personal name, description, activation, inputs,
   sources, safeguards, a synthetic example, checks and final format. Start from
   `templates/personal-skill.md`. Keep the source at `skills/<name>/SKILL.md` in the
   Outeredge workspace.
3. Show a preview or diff, then save only after the user's explicit consent. A refused
   draft is not installed. Registering the skill in a client-recognised directory is a
   separate, optional action.
4. Test the saved draft on local fixtures. Verify that it produces the documented outline
   and that it does not activate on unrelated requests. Install with confirmation,
   preserve local edits and allow rollback to the previous revision. Never overwrite the
   distributed `outeredge` skill and never publish a personal skill to a public
   catalogue.
