# Setup, deferral and local preferences

Setup is optional. A new user gets an answer first and is never asked to fill in a profile before the first useful result. Everything saved stays on the user's device; Outeredge has no preferences table, sync, endpoint or tool.

## Flow

1. **A request is present.** Do the work. Ask only what identifies the instrument or the period.
2. **No request.** Offer *Give me a brief*, *Set up in three questions*, *Use without saving*.
3. **Saved state.** When the session can reach the user's own device, read only the state index (`state.json`) at the resolved location. Read nothing else to decide whether to offer setup. If the index cannot be read, treat the state as unknown, not as absent.
4. **Offer once, after the first useful result**: "Do you want me to remember the markets you follow and the brief format on this device?" Offer it only when the session can reach the user's own device and the workspace helper below runs (`status` succeeds). Skip it for a single value or an urgent answer and wait for the next natural moment.
5. **On acceptance of that offer.** Show the path that will be used, save only what the offer named and the user confirmed, atomically, and confirm with one line. Do not add the other questions. The three questions below are asked only when the user chose *Set up in three questions* or said "Set up Outeredge". No download, extra login, audit, loop or model activation comes with setup.
6. **When the user wants help through the session**, the operational proposal comes first. Never end a reply with two competing requests.

## The three optional questions (one turn, in the user's language)

> 1. Which markets or instruments do you follow most? One is enough.
> 2. How do you usually work? For example intraday, swing, macro research or model building.
> 3. How do you like the brief? Concise, explained or quantitative. I can use charts and tables when they help.
>
> You can skip any answer. I will use the session's language and time zone until you change them.

Ask for name, background, experience, favourite themes, hours, benchmarks or exploration level only when the answer improves a task at hand. If the user already said it, propose the value instead of asking again. Never infer wealth, income, risk tolerance or experience from wording alone.

Example: the first request is "Brief me on ES and rates for the US open". Deliver the brief with its visual first. With no profile, offer "Do you want me to remember ES, rates and this format on this device?" On yes, save only that. Do not ask for markets again and do not push the other two questions. Ask about the horizon later, only when it actually changes which research windows to use.

## State and reminders

| Situation or choice | What is saved | What happens next |
|---|---|---|
| No folder or profile | Nothing | State unknown. The offer stays discreet and never blocks work |
| "Skip" or no answer | Nothing on disk | No more setup offers in this session. No promise of memory across sessions |
| "Remind me in 7 days on this device" | Only `state.json` with `setup: deferred` and `defer_until_utc`, after showing the path | Silent until then; at the first relevant request after that, offer once |
| "Don't ask again on this device" | Only `setup: dismissed`, if writing is allowed | Setup resumes only when the user asks for it |
| Partial setup | Confirmed categories and `setup: partial` | Ask at most one useful detail at the right moment; never re-show the form |
| Setup complete | `setup: ready` and explicit preferences | Continue silently. Support show, change, forget and export |
| Path denied, file corrupt or a newer schema version | Nothing is overwritten | Session mode, a short error and a recovery proposal |

A deferral that survives the session needs a saved marker. If the user wants no writes at all, the absence of a file cannot identify someone who already declined: accept that, and do not work around it with a different hidden folder. On a device without memory, do not open every conversation with the same questionnaire.

**Completing over time.** After a recurring preference, offer a concrete gesture: "Shall I use Rome time and the ES versus ZN comparison in future briefs too?" A one-off correction applies to the current request only. Never save guesses.

`state.json` after an explicit deferral needs three fields:

```json
{"schema_version": 1, "setup": "deferred", "defer_until_utc": "2026-12-28T08:00:00Z"}
```

`setup` is one of `deferred | dismissed | partial | ready`. A missing or unreadable file is handled in memory only. `defer_until_utc` is used only with `deferred`.

## Where it is saved

Default device locations, when the user chose nothing else:

| System | Base |
|---|---|
| macOS | `~/Library/Application Support/Outeredge/` |
| Linux | `$XDG_DATA_HOME/outeredge/` when that variable is set to a valid absolute path, otherwise `~/.local/share/outeredge/` |
| Windows | LocalAppData, normally `%LOCALAPPDATA%\Outeredge\` |

A custom path is shown, resolved and confirmed before use. If the chosen location is not mounted, do not start a second profile elsewhere. In a remote harness, sandbox or container, confirm that the path is on the user's own device first; otherwise stay session-only.

## How it is saved

Write only through the workspace helper bundled with this skill, `<skill folder>/scripts/workspace/workspace.py`, run with the interpreter that exists on the system. Call it with an argument vector, never a composed shell string, and never put a path on the command line: paths (`root`, `to`) and data go in one JSON object on stdin. Spec section 4.2 of the Workspace design is the layout this helper implements.

| Command | Stdin JSON (all keys optional unless noted) | Effect |
|---|---|---|
| `status` | `{"root"}` | Resolve the root and report the state; creates nothing |
| `read <category>...` | `{"root"}` | Return the named categories only |
| `write <category> --expect-revision N` | `{"root", "data"}` (`data` required) | Replace that category if its revision is still N; revision becomes N+1 |
| `defer --days N` or `defer --until <UTC>` | `{"root"}` | Write only `state.json` with `setup: deferred` |
| `dismiss` | `{"root"}` | Write only `state.json` with `setup: dismissed` |
| `export <category>...` | `{"root", "to"}` (`to` required) | Copy the named categories to a new file chosen by the user |
| `forget <category>...` | `{"root"}` | Delete the named categories only |

Categories and files: `preferences` → `preferences.json`, `markets` → `profile/markets.json`, `presentation` → `profile/presentation.json`, `about` → `profile/about-me.md`, `interests` → `profile/research-interests.md`. Every JSON category carries `schema_version` and `revision` (0 when absent). `workspace.json` indexes the categories that exist, with paths relative to the root.

Output is one JSON object on stdout. `status` returns `{"schema_version", "root", "setup", "defer_until_utc", "writable", "categories": {"<name>": {"revision": n}}}`; `read` returns `{"categories": {"<name>": {...}}}`. Failures return `{"error": {"code", "message"}}` with sanitised text and exit codes `2` invalid input, `3` revision conflict, `4` denied, locked or unwritable, `5` newer or unknown schema (read-only). Exit `0` means success.

If the helper is missing, cannot run here, or reports a newer schema, keep the choices for this session only and say so.

Load `markets` for a brief and `presentation` for rendering. Do not send the rest of the profile to the model or the server. Tell the user which saved preferences shaped an answer and how to change them.

Never save holdings, positions, orders, account details, credentials or other sensitive data. Past market views are saved only as dated hypotheses with a source and the conditions that would invalidate them, and are never presented later as current fact.
