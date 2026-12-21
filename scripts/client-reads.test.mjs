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

test("SOFR and IORB use parallel reads from their respective sources", () => {
  const skill = readFileSync(new URL("../plugins/outeredge/skills/outeredge/SKILL.md", import.meta.url), "utf8")
  const recipe = skill.split("For the SOFR–IORB gap")[1].split("Drill down")[0]
  assert.match(recipe, /query_liquidity reads in parallel/)
  const requests = [...recipe.matchAll(/: (\{.*\})$/gm)].map(match => JSON.parse(match[1]).request)
  assert.deepEqual(requests, [
    {operation: "latest", series: "reference_rates", fields: ["SOFR_Rate"]},
    {operation: "latest", series: "fed_liquidity", fields: ["IORB_Rate"]}
  ])
  assert.match(recipe, /as_of\.SOFR_Rate.*stale.*record_date/)
  assert.match(skill, /query_economic_state.*when exposed/)
})

test("direct and delegated plans preserve selected evidence within shared quotas", async () => {
  const replay = async delegated => {
    const calls = []
    let active = 0, news = 0, peak = 0, newsPeak = 0
    const owner = delegated ? "documents" : "parent"
    const evidence = await wave([
      {id: "rates", service: "market", tool: "query_rates"},
      {id: "articles", service: "news", owner, tool: "list_articles",
        refine: items => [{
          id: "bullets", service: "news", tool: "get_article_bullets",
          args: {ids: items.filter(item => item.has_summary).map(item => item.id)}
        }]},
      {id: "papers", service: "news", owner, tool: "get_research"}
    ], async (tool, args) => {
      calls.push(tool)
      peak = Math.max(peak, ++active)
      if (tool !== "query_rates") newsPeak = Math.max(newsPeak, ++news)
      await delay(2)
      active--
      if (tool !== "query_rates") news--
      if (tool === "list_articles") return [{id: 12, has_summary: true}, {id: 14, has_summary: false}]
      if (tool === "get_article_bullets") return args.ids
      if (tool === "get_research") return {state: "partial", titleOnly: true}
      return {state: "ok"}
    }, read, {
      maxCalls: 4, concurrency: 2, quotas: {news: 1},
      ownerBudgets: delegated ? {parent: 1, documents: 3} : {}
    })
    assert.deepEqual(evidence.bullets, [12])
    assert.equal(evidence.papers.state, "partial")
    assert.equal(peak, 2)
    assert.equal(newsPeak, 1)
    assert.equal(new Set(calls).size, 4)
    assert.equal(calls.length, 4)
    return evidence
  }
  assert.deepEqual(await replay(true), await replay(false))
})

test("worker follow-ups cannot borrow the parent reserve or invent another owner", async () => {
  const calls = []
  const result = await wave([
    {id: "screen", owner: "worker", service: "news", tool: "get_research",
      refine: () => [{id: "extra", owner: "parent", service: "news", tool: "get_research_detail"}]},
    {id: "unknown", owner: "other", service: "news", tool: "list_articles"},
    {id: "verify", service: "market", tool: "query_options"}
  ], async tool => { calls.push(tool); return "ok" }, read,
  {maxCalls: 2, ownerBudgets: {parent: 1, worker: 1}, concurrency: 1})
  assert.deepEqual(calls, ["get_research", "query_options"])
  assert.equal(result.screen, "ok")
  assert.equal(result.verify, "ok")
  assert.equal(result.unknown.code, "call_budget")
  assert.equal(result.extra.code, "call_budget")
})

test("failed attempts count and invalid allocations never start reads", async () => {
  let calls = 0
  const invoke = async () => { calls++; throw Error("unavailable") }
  for (const plan of [
    {maxCalls: 1, ownerBudgets: {parent: 1, worker: 1}},
    {maxCalls: -1}, {ownerBudgets: {worker: 1.5}}
  ]) await assert.rejects(wave(jobs, invoke, read, plan), /budget/)
  const empty = await wave(jobs, invoke, read, {maxCalls: 0})
  assert.equal(empty[0].code, "call_budget")
  assert.equal(calls, 0)
  const result = await wave(jobs, invoke, read, {maxCalls: 1})
  assert.equal(calls, 1)
  assert.equal(result[0].code, "call_or_decode_failed")
  assert.equal(result[1].code, "call_budget")
})
