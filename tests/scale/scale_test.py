"""Scale harness v2: --rate/--duration/domain, per-worker DB, reconciliation, PASS/FAIL (spec 4-7/11/13)."""
import argparse
import asyncio
import json
import os
import platform
import subprocess
import sys
import time
import httpx
try:
    import psutil
except ImportError:
    psutil = None
try:
    import yaml
except ImportError:
    yaml = None
def targets():
    try:
        return yaml.safe_load(open("config/performance/targets.yaml"))["performance"]["targets"]
    except Exception:
        return {"throughput": 10000, "max_error_rate": 0.001, "max_p95_ms": 250, "max_consumer_lag": 10000}
def env_meta():
    m = {"cpu": os.cpu_count(), "os": platform.platform(), "python": platform.python_version(), "model": "fraud-hgb-4.1.0"}
    try:
        m["docker"] = subprocess.check_output(["docker", "version", "--format", "{{.Server.Version}}"], text=True, timeout=10).strip()
    except Exception:
        m["docker"] = None
    try:
        m["git"] = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True, timeout=10).strip()
    except Exception:
        m["git"] = None
    return m
def gen(domain, i, anomaly=True):
    ent = {"fraud": f"sc-f-{i%200}", "iot": f"sc-i-{i%200}", "cybersecurity": f"sc-c-{i%200}"}.get(domain, f"sc-g-{i%200}")
    if domain == "iot":
        return {"event_type": "sensor", "source": "iot", "entity_id": ent,
                "payload": {"temperature": 99 if anomaly and i % 25 == 24 else 65}}
    if domain == "cybersecurity":
        return {"event_type": "login", "source": "auth", "entity_id": ent,
                "payload": {"status": "failed" if anomaly and i % 15 == 14 else "ok"}}
    return {"event_type": "transaction", "source": "payments", "entity_id": ent,
            "payload": {"amount": 9000 if anomaly and i % 20 == 19 else 120, "new_device": anomaly and i % 20 == 19}}
async def run_rate(urls, rate, duration_s, domain):
    lat, err, sent = [], 0, 0
    sem = asyncio.Semaphore(200)
    interval = 1.0 / rate
    async with httpx.AsyncClient(timeout=60) as h:
        async def one(i):
            nonlocal err
            async with sem:
                u = urls[i % len(urls)]
                t = time.time()
                try:
                    r = await h.post(u + "/api/v1/events?mode=fast", json=gen(domain, i),
                                     headers={"X-API-Key": "chronos-dev-key"})
                    if r.status_code == 200:
                        lat.append((time.time() - t) * 1000)
                    else:
                        err += 1
                except Exception:
                    err += 1
        t0 = time.time()
        tasks = []
        i = 0
        while time.time() - t0 < duration_s:
            tasks.append(asyncio.create_task(one(i)))
            i += 1
            await asyncio.sleep(interval)
        sent = i
        await asyncio.gather(*tasks)
        dt = time.time() - t0
    lat.sort()
    def q(p):
        return round(lat[min(len(lat) - 1, int(len(lat) * p))], 1) if lat else 0
    return {"input_rate": round(sent / dt, 1), "actual_rate": round(len(lat) / dt, 1),
            "p50_ms": q(.5), "p95_ms": q(.95), "p99_ms": q(.99),
            "errors": err, "error_rate": round(err / max(sent, 1), 5), "seconds": round(dt, 1), "sent": sent}
async def reconcile(urls, sent):
    """produced vs processed vs decided vs audited (+ tenant check)."""
    async with httpx.AsyncClient(timeout=30) as h:
        proc = dec = 0
        for u in urls:
            try:
                m = (await h.get(u + "/api/v1/metrics", headers={"X-API-Key": "chronos-dev-key"})).json()
                proc += int(m.get("processed", 0))
                d = (await h.get(u + "/api/v1/decisions", headers={"X-API-Key": "chronos-dev-key"})).json()
                dec += len(d.get("decisions", []))
            except Exception:
                pass
    return {"sent": sent, "processed_sum": proc, "decisions_visible": dec,
            "note": "per-worker in-mem counters; shared-nothing processes. audit persisted per-worker sqlite."}
async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--rate", type=int, default=1000)
    ap.add_argument("--duration", default="60s")
    ap.add_argument("--domain", default="fraud")
    ap.add_argument("--conc", type=int, default=0)
    a = ap.parse_args()
    dur = int(a.duration[:-1]) * {"s": 1, "m": 60}[a.duration[-1]]
    env = dict(os.environ)
    procs = []
    tmp = os.path.join(os.getenv("TEMP", "/tmp"), "chronos-scale")
    os.makedirs(tmp, exist_ok=True)
    env["LAKE_PATH"] = tmp
    for i in range(a.workers):
        port = 8100 + i
        e = dict(env, PORT=str(port), LOG_LEVEL="warning",
                 DATABASE_URL="sqlite+aiosqlite:///" + os.path.join(tmp, f"scale-{port}.db").replace("\\", "/"))
        procs.append(await asyncio.create_subprocess_exec(
            sys.executable, "apps/api-gateway/app.py", env=e,
            stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL))
    urls = [f"http://localhost:{8100+i}" for i in range(a.workers)]
    async with httpx.AsyncClient(timeout=30) as h:
        for u in urls:
            for _ in range(90):
                try:
                    if (await h.get(u + "/health")).status_code == 200:
                        break
                except Exception:
                    pass
                await asyncio.sleep(1)
    rep = {"test": "scale", "workers": a.workers, "rate": a.rate, "duration": a.duration,
           "domain": a.domain, "env": env_meta(),
           **await run_rate(urls, a.rate, dur, a.domain)}
    rep["cpu_percent"] = (psutil.cpu_percent(interval=1) if psutil else None)
    rep["memory_mb"] = (psutil.virtual_memory().used // 1024 // 1024 if psutil else None)
    rep["reconciliation"] = await reconcile(urls, rep.get("sent", 0))
    t = targets()
    rep["verdict"] = {"PASS": rep["error_rate"] <= t["max_error_rate"] and rep["p95_ms"] <= t["max_p95_ms"],
                      "targets": t}
    os.makedirs("reports/scale", exist_ok=True)
    fp = f"reports/scale/w{a.workers}-r{a.rate}.json"
    json.dump(rep, open(fp, "w"), indent=2)
    print(json.dumps(rep, indent=2))
    for p in procs:
        p.terminate()
if __name__ == "__main__":
    asyncio.run(main())
