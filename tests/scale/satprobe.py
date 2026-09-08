"""Separate server-side vs client-perceived latency under flood (spec: find TRUE saturation)."""
import argparse
import asyncio
import statistics
import time
import httpx
async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rate", type=int, default=150)
    ap.add_argument("--duration", default="30s")
    a = ap.parse_args()
    dur = int(a.duration[:-1]) * {"s": 1, "m": 60}[a.duration[-1]]
    urls = ["http://localhost:8000", "http://localhost:8010", "http://localhost:8011"]
    cli, srv = [], []
    sem = asyncio.Semaphore(60)
    async with httpx.AsyncClient(timeout=60) as h:
        async def one(i):
            async with sem:
                t = time.time()
                try:
                    r = await h.post(urls[i % 3] + "/api/v1/events?mode=fast",
                                     json={"event_type": "telemetry", "source": "sat",
                                           "entity_id": f"sat-{i % 100}", "payload": {}},
                                     headers={"X-API-Key": "chronos-dev-key"})
                    if r.status_code == 200:
                        cli.append((time.time() - t) * 1000)
                        srv.append(r.json().get("latency_ms", -1))
                except Exception:
                    pass
        t0 = time.time()
        tasks = []
        i = 0
        while time.time() - t0 < dur:
            for _ in range(max(1, a.rate // 10)):
                tasks.append(asyncio.create_task(one(i)))
                i += 1
            await asyncio.sleep(0.1)
        await asyncio.gather(*tasks)
    def q(x, p):
        x = sorted(x)
        return round(x[min(len(x) - 1, int(len(x) * p))], 1) if x else 0
    print("n=%d client p50=%s p95=%s | server p50=%s p95=%s" % (
        len(cli), q(cli, .5), q(cli, .95), q([s for s in srv if s >= 0], .5), q([s for s in srv if s >= 0], .95)))
asyncio.run(main())
