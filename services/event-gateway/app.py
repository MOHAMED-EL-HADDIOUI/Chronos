import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../packages"))
"""event-gateway: REST/batch/WS ingest, auth, validation, dedup, rate-limit, routing (spec 8)."""
from fastapi import FastAPI, Depends, WebSocket
from pydantic import BaseModel
from typing import Any
import time
from collections import defaultdict
from chronos_common.events import ChronosEvent, check_compat
from chronos_common import bus
from chronos_common.security import api_key_auth
from chronos_common.logging import get_logger, new_trace
log = get_logger("event-gateway")
app = FastAPI(title="chronos-event-gateway", version="1.0.0")
_rate: dict[str, list[float]] = defaultdict(list)
def rate_ok(tenant: str, limit: int = 1000) -> bool:
    now = time.time(); arr = [t for t in _rate[tenant] if now-t < 1.0]
    _rate[tenant] = arr
    if len(arr) >= limit: return False
    _rate[tenant].append(now); return True
class Ingest(BaseModel):
    event_type: str; source: str; entity_id: str
    tenant_id: str = "tenant-001"; payload: dict[str, Any] = {}; schema_version: str = "v1"
@app.get("/health")
async def health(): return {"status":"ok","service":"event-gateway"}
@app.get("/metrics")
async def metrics(): return {"bus": bus.METRICS}
@app.post("/api/v1/events")
async def ingest(e: Ingest, ctx=Depends(api_key_auth)):
    if not rate_ok(e.tenant_id): return {"error":{"code":"RATE_LIMITED","message":"too many requests","trace_id":new_trace()}}
    try: check_compat(e.schema_version)
    except ValueError as ex: bus.send_dlq(e.model_dump(), str(ex)); return {"error":{"code":"EVENT_SCHEMA_INVALID","message":str(ex),"trace_id":new_trace()}}
    try: ev = ChronosEvent(**e.model_dump())
    except Exception as ex: bus.send_dlq(e.model_dump(), str(ex)); return {"error":{"code":"EVENT_SCHEMA_INVALID","message":str(ex),"trace_id":new_trace()}}
    ok = bus.publish("chronos.events.raw", ev.model_dump(mode="json"))
    bus.audit({"who":e.tenant_id,"what":"ingest","when":time.time(),"input":ev.event_id,"trace_id":ev.trace_id})
    return {"event_id": ev.event_id, "trace_id": ev.trace_id, "deduped": not ok}
@app.post("/api/v1/events/batch")
async def batch(items: list[Ingest], ctx=Depends(api_key_auth)):
    return {"accepted": sum(1 for _ in items), "results": [await ingest(i, ctx) for i in items]}
@app.get("/api/v1/events")
async def listing(ctx=Depends(api_key_auth)): return {"events": list(bus._store["chronos.events.raw"])[-50:]}
@app.get("/api/v1/events/stream")
async def stream_info(): return {"ws": "/ws/events"}
@app.websocket("/ws/events")
async def ws(ws: WebSocket):
    await ws.accept(); q = bus.subscribe("chronos.events.raw")
    try:
        while True: await ws.send_json(await q.get())
    except Exception: pass
if __name__ == "__main__":
    import uvicorn; uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT","8001")))
