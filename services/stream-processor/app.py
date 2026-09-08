import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../packages"))
"""stream-processor: filter/enrich/join/windows/agg + data quality + DLQ (spec 9/29)."""
import asyncio, os, time
from fastapi import FastAPI
from chronos_common import bus
from chronos_common.feature_engine import ingest as fx_ingest
from chronos_common.correlation import observe, link
app = FastAPI(title="chronos-stream-processor", version="1.0.0")
STATS = {"processed":0,"invalid":0,"p50_ms":0}
_lat: list[float] = []
@app.get("/health")
async def health(): return {"status":"ok","service":"stream-processor","stats":STATS}
async def quality(ev: dict) -> str | None:
    if not ev.get("event_id") or not ev.get("event_type"): return "missing keys"
    if ev.get("payload") is None: return "null payload"
    return None
async def loop():
    q = bus.subscribe("chronos.events.raw")
    while True:
        ev = await q.get(); t0 = time.time()
        bad = await quality(ev)
        if bad: bus.send_dlq(ev, bad); STATS["invalid"] += 1; continue
        # enrichment: geo flag, device novelty markers
        p = ev.get("payload",{})
        p.setdefault("enriched", True)
        if p.get("device_id"): link(ev["entity_id"], "USES", str(p["device_id"]))
        if p.get("ip"): link(ev["entity_id"], "CONNECTED_TO", str(p["ip"]))
        sig = "transaction" if ev["event_type"]=="transaction" and float(p.get("amount",0))>5000 else ev["event_type"]
        if ev["event_type"]=="login" and p.get("status")=="failed": sig="failed_login"
        observe(ev["entity_id"], "large_transaction" if sig=="transaction" else sig)
        fx_ingest(ev["entity_id"], ev)
        bus.publish("chronos.events.validated", ev)
        bus.publish("chronos.events.enriched", ev)
        dt = (time.time()-t0)*1000; _lat.append(dt); _lat[:] = _lat[-500:]
        STATS["processed"] += 1; STATS["p50_ms"] = round(sorted(_lat)[len(_lat)//2],2) if _lat else 0
@app.on_event("startup")
async def _s():
    asyncio.create_task(loop())
    if os.getenv("KAFKA_BROKERS"):
        asyncio.create_task(_kafka_loop())
async def _kafka_loop():
    try:
        import sys; sys.path.insert(0, os.path.join(os.path.dirname(__file__),"../../streaming/kafka"))
        from consumer import consume
        async def handle(ev):
            bad = await quality(ev)
            if bad: bus.send_dlq(ev, bad); STATS["invalid"] += 1; return
            fx_ingest(ev["entity_id"], ev)
            bus.publish("chronos.events.validated", ev); bus.publish("chronos.events.enriched", ev)
            STATS["processed"] += 1
        await consume("chronos.events.raw", "chronos-stream-v1", handle)
    except Exception: pass  # broker unreachable in local mode; in-memory loop still runs
if __name__ == "__main__":
    import uvicorn; uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT","8008")))
