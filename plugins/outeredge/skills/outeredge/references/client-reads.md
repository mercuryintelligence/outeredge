# Bounded reads in a JavaScript client

For [delegated research](delegated-research.md), the limits below apply to one invocation. Route all requests through one parent queue or split the remaining slots, calls and service limits before launching workers. Never give each worker the full quota. A worker can return selected IDs for the parent to read. Reuse earlier results and pass only the time left until the original deadline.

Use only authorized read tools from the connected catalogue. Each job supplies a unique string ID, service, tool and arguments. The invoke adapter must honor the abort signal and any per-service rate limits. Within a wave, quotas constrain concurrent jobs per service. The host owns per-service call budgets, rate limits and physical concurrency across waves. A deadline stops waiting and requests cancellation. Before reusing a slot, the host must confirm that the previous request has settled. If it cannot, stop after that wave. The deadline covers the entire group, including queue time. Set the budget from the remaining time for the question.

For one parent queue, assign trusted owner labels before submitting jobs. For example, use `{maxCalls: 12, ownerBudgets: {parent: 6, documents: 6}, concurrency: 3, quotas: {news: 1}}` and mark the document jobs with `owner: "documents"`. Every follow-up inherits its initiating owner. An unlisted or exhausted owner gets a call-budget failure when allocations are supplied. Without allocations all reads share maxCalls. Each invocation must perform exactly one read. Count retries as new jobs. The host enforces authorization, elapsed-time rate limits and accounting across separate invocations.

The read adapter should prefer structuredContent, unwrap result where appropriate and inspect isError, data.error, status, freshness, warnings, coverage and pagination. If only text is available, check for rows after the header. Preserve missing or stale states and units. Return a short evidence record.

```javascript
export async function wave(jobs, invoke, read, {
  concurrency = 4, timeoutMs = 10000, quotas = {},
  maxCalls = Number.MAX_SAFE_INTEGER, ownerBudgets = {}
} = {}) {
  const remaining = new Map(Object.entries(ownerBudgets))
  for (const bound of [concurrency, timeoutMs, ...Object.values(quotas)]) {
    if (!Number.isSafeInteger(bound) || bound < 1) throw Error("Invalid bound")
  }
  for (const calls of [maxCalls, ...remaining.values()]) {
    if (!Number.isSafeInteger(calls) || calls < 0) throw Error("Invalid call budget")
  }
  if ([...remaining.values()].reduce((a, b) => a + b, 0) > maxCalls)
    throw Error("Overallocated call budget")
  let available = maxCalls
  if (new Set(jobs.map(j => j.id)).size !== jobs.length) throw Error("Duplicate job ID")
  const seen = new Set(jobs.map(j => j.id))
  const pending = jobs.slice()
  const running = new Set()
  const counts = new Map()
  const results = new Map()
  const deadline = Date.now() + timeoutMs

  async function run(job) {
    const controller = new AbortController()
    let timer
    try {
      const ms = deadline - Date.now()
      if (ms <= 0) throw Error("deadline")
      const timeout = new Promise((_, reject) => {
        timer = setTimeout(() => {
          reject(Error("deadline"))
          controller.abort()
        }, ms)
      })
      const call = async () => read(job, await invoke(job.tool, job.args, controller.signal))
      const evidence = await Promise.race([call(), timeout])
      results.set(job.id, evidence)
      if (job.refine && Date.now() < deadline) {
        const children = job.refine(evidence)
        for (const child of children) {
          if (!seen.has(child.id)) {
            seen.add(child.id)
            pending.push({...child, owner: job.owner})
          }
        }
      }
    } catch (error) {
      results.set(job.id, {
        state: "failed",
        code: error?.message === "deadline" ? "deadline" : error?.code ?? "call_or_decode_failed"
      })
    } finally {
      clearTimeout(timer)
    }
  }

  while (pending.length || running.size) {
    const index = pending.findIndex(job =>
      (counts.get(job.service) ?? 0) < (quotas[job.service] ?? concurrency))
    if (running.size >= concurrency || index < 0) {
      if (!running.size) throw Error("No eligible job")
      await Promise.race(running)
      continue
    }
    const [job] = pending.splice(index, 1)
    const owner = job.owner ?? "parent"
    const allowance = remaining.get(owner) ?? 0
    if (!available || (remaining.size && !allowance)) {
      results.set(job.id, {state: "failed", code: "call_budget"})
      continue
    }
    available--
    if (remaining.size) remaining.set(owner, allowance - 1)
    counts.set(job.service, (counts.get(job.service) ?? 0) + 1)
    const task = run(job).finally(() => {
      running.delete(task)
      counts.set(job.service, counts.get(job.service) - 1)
    })
    running.add(task)
  }
  return Object.fromEntries(Array.from(seen, id => [id, results.get(id)]))
}
```

Submit independent reads together. An optional synchronous job.refine(evidence) returns an array of selected child jobs, or an empty array when the evidence is sufficient. Give each new job a unique ID. Repeated child IDs run only once. When an ID becomes known, schedule its follow-up using the remaining budget and the same global limit. Keep pages of a stream ordered. Do not retry the whole group. If the client cannot execute JavaScript, use parallel calls in a turn or the available native multi-item calls.
