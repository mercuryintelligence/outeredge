# Bounded reads in a JavaScript client

Use only authorized read tools from the connected catalogue. Each job supplies a unique string ID, service, tool and arguments. The invoke adapter must honor the abort signal and any per-service rate limits. Quotas here constrain concurrent calls per service. The deadline covers the entire group, including queue time. Set the budget from the remaining time for the question.

The read adapter should prefer structuredContent, unwrap result where appropriate and inspect isError, data.error, status, freshness, warnings, coverage and pagination. If only text is available, check for rows after the header. Preserve missing or stale states and units. Return a short evidence record.

```javascript
export async function wave(jobs, invoke, read, {concurrency = 4, timeoutMs = 10000, quotas = {}} = {}) {
  for (const bound of [concurrency, timeoutMs, ...Object.values(quotas)]) {
    if (!Number.isSafeInteger(bound) || bound < 1) throw Error("Invalid bound")
  }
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
            pending.push(child)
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
