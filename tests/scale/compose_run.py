"""Distributed scale run vs compose gateways: rate-paced flood + reconcile + PG audit check."""
import argparse
import asyncio
import json
import os
import time
import httpx
try:
    import asyncpg
except ImportError:
    asyncpg = None
URLS = ["http://localhost:8000", "http://localhost:8010", "http://localhost:8011"]
def pg_count():
    try:
        import subprocess
        out = subprocess.check_output(["docker", "exec", "chronos-postgres-1", "psql",
                                       "-U", "chronos", "-tAc", "SELECT count(*) FROM decisions"],
                                      text=True, timeout=30)
        return int(out.strip())
    except Exception as e:
        return f"ERR {str(e)[:80]}"
H = {"X-API-Key": "chronos-dev-key"}
def gen(i):
    return {"event_type": "transaction", "source": "payments", "entity_id": f"kx-{i % 500}",
            "payload": {"amount": 9000 if i % 20 == 19 else 120, "new_device": i % 20 == 19}}
async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rate", type=int, default=50)
    ap.add_argument("--duration", default="60s")
    a = ap.parse_args()
    dur = int(a.duration[:-1]) * {"s": 1, "m": 60}[a.duration[-1]]
    lat, err, acts = [], 0, {}
    sem = asyncio.Semaphore(60)
    async with httpx.AsyncClient(timeout=60) as h:
        async def one(i):
            nonlocal err
            async with sem:
                t = time.time()
                try:
                    r = await h.post(URLS[i % 3] + "/api/v1/events?mode=fast", json=gen(i), headers=H)
                    if r.status_code == 200:
                        b = r.json()
                        lat.append((time.time() - t) * 1000)
                        acts[b["decision"]["action"]] = acts.get(b["decision"]["action"], 0) + 1
                    else:
                        err += 1
                except Exception:
                    err += 1
        t0 = time.time()
        tasks = []
        i = 0
        tick = 0.1
        per_tick = max(1, int(a.rate * tick))
        while time.time() - t0 < dur:
            for _ in range(per_tick):
                tasks.append(asyncio.create_task(one(i)))
                i += 1
            await asyncio.sleep(tick)
        sent = i
        await asyncio.gather(*tasks)
        dt = time.time() - t0
        proc = 0
        for u in URLS:
            try:
                m = (await h.get(u + "/api/v1/metrics", headers=H)).json()
                proc += int(m.get("processed", 0))
            except Exception:
                pass
    pg_before = pg_count()
    lat.sort()
    def q(p):
        return round(lat[min(len(lat) - 1, int(len(lat) * p))], 1) if lat else 0
    pg_after = pg_count()
    import time as _t
    _t.sleep(8)  # allow 2s batch flushers to drain before reconciling
    pg_after = pg_count()
    rep = {"rate": a.rate, "duration": a.duration, "sent": sent,
           "actual_rate": round(len(lat) / dt, 1), "p50_ms": q(.5), "p95_ms": q(.95), "p99_ms": q(.99),
           "errors": err, "error_rate": round(err / max(sent, 1), 5), "actions": acts,
           "processed_sum": proc, "pg_before": pg_before, "pg_after": pg_after,
           "pg_added": (pg_after - pg_before) if isinstance(pg_after, int) and isinstance(pg_before, int) else None,
           "seconds": round(dt, 1)}
    os.makedirs("reports/scale", exist_ok=True)
    json.dump(rep, open(f"reports/scale/compose-r{a.rate}.json", "w"), indent=2)
    print(json.dumps(rep, indent=2))
asyncio.run(main())
