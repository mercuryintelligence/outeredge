import {readFileSync} from "node:fs"
import test from "node:test"
import assert from "node:assert/strict"
import {setTimeout as delay} from "node:timers/promises"

const source = readFileSync(new URL("../plugins/outeredge/skills/outeredge/references/client-reads.md", import.meta.url), "utf8")
const snippet = source.split("```javascript\n")[1].split("```")[0]
const {wave} = await import("data:text/javascript," + encodeURIComponent(snippet))
const jobs = Array.from({length: 6}, (_, id) => ({id: String(id), service: id < 3 ? "a" : "b", tool: id}))
const read = (_, value) => value

test("six independent reads overlap within global and service limits", async () => {
  let peak = 0, active = 0, a = 0, maxA = 0
  const result = await wave(jobs, async id => {
    peak = Math.max(peak, ++active)
    if (id < 3) maxA = Math.max(maxA, ++a)
    await delay(4)
    active--
    if (id < 3) a--
    if (id === 1) throw Error("unavailable")
    return {state: id === 4 ? "partial" : "ok"}
  }, read, {concurrency: 3, quotas: {a: 1}})
  assert.equal(peak, 3)
  assert.equal(maxA, 1)
  assert.deepEqual(Object.values(result).map(x => x.state), ["ok", "failed", "ok", "ok", "partial", "ok"])
})

test("a hung branch cannot erase the catalogue or force a retry", async () => {
  let aborted = false
  const calls = []
  const result = await wave(jobs.slice(0, 2), async (id, _, signal) => {
    calls.push(id)
    if (!id) return {ids: [8, 12]}
    signal.addEventListener("abort", () => { aborted = true })
    return new Promise(() => {})
  }, read, {timeoutMs: 40})
  assert.equal(result[1].code, "deadline")
  assert.equal(aborted, true)
  assert.deepEqual(calls, [0, 1])
  const selected = result[0].ids
  await wave([{id: "bullets", service: "news", tool: "get_article_bullets", args: {ids: selected}}],
    async (tool, args) => calls.push([tool, args.ids]), read)
  assert.deepEqual(calls, [0, 1, ["get_article_bullets", [8, 12]]])
})

test("invalid plans fail before a call", async () => {
  await assert.rejects(wave(jobs, null, read, {concurrency: 0}), /bound/)
  await assert.rejects(wave([jobs[0], jobs[0]], null, read), /Duplicate/)
})

test("selected children follow their parent without waiting for unrelated work", async () => {
  const events = []
  let finish
  const blocked = new Promise(resolve => { finish = resolve })
  const results = await wave([
    {id: "slow", tool: "slow", service: "market"},
    {id: "list", tool: "list_articles", service: "news",
      refine: ids => [{id: "read", tool: "get_article_bullets", args: {ids}, service: "news"}]},
  ], async (tool, args) => {
    if (tool === "slow") {
      await blocked
      events.push("done")
    } else if (tool === "list_articles") {
      events.push("catalogue")
      return [2, 4]
    } else {
      events.push(args.ids)
      finish()
      return "evidence"
    }
  }, read, {concurrency: 2, timeoutMs: 200})
  assert.deepEqual(events, ["catalogue", [2, 4], "done"])
  assert.equal(results.read, "evidence")
})

test("the one-call fixing recipe selects the two exact field names", () => {
  const skill = readFileSync(new URL("../plugins/outeredge/skills/outeredge/SKILL.md", import.meta.url), "utf8")
  const args = JSON.parse(skill.match(/query_liquidity once with (\{.*\})\./)[1])
  assert.deepEqual(args.request, {operation: "latest", series: "fed_liquidity", fields: ["SOFR_Rate", "IORB_Rate"]})
})
