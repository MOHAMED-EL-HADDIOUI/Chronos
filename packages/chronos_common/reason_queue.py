"""Async LLM queue: fast decisions don't block on reasoning (spec 19/20).
Topics: chronos.reasoning.requests / .responses / .dlq. Priority + timeout + retry + dedup + cancel."""
import asyncio, time
Q: asyncio.PriorityQueue = asyncio.PriorityQueue()
SEEN: set = set(); DONE: dict = {}; CANCEL: set = set()
async def submit(decision_id: str, payload: dict, priority: int = 5):
    key = payload.get("prompt_hash", decision_id)
    if key in SEEN: return {"deduped": True}
    SEEN.add(key); await Q.put((priority, time.time(), {"id": decision_id, "payload": payload, "retries": 0}))
    return {"queued": decision_id}
async def worker(fn, timeout: float = 25.0):
    while True:
        prio, ts, job = await Q.get()
        if job["id"] in CANCEL: continue
        try:
            DONE[job["id"]] = await asyncio.wait_for(fn(job["payload"]), timeout)
        except Exception as e:
            job["retries"] += 1
            if job["retries"] < 2: await Q.put((prio, time.time(), job))
            else: DONE[job["id"]] = {"error": str(e)}
