import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../packages"))
"""incident-service: lifecycle OPEN->...->CLOSED + correlation (spec 39/25)."""
import os, time, uuid
from fastapi import FastAPI, Depends
from pydantic import BaseModel
from chronos_common import bus
from chronos_common.security import api_key_auth
app = FastAPI(title="chronos-incident-service", version="1.0.0")
INC: dict = {}
FLOW = ["OPEN","INVESTIGATING","MITIGATED","RESOLVED","CLOSED"]
class NewInc(BaseModel):
    severity: str = "HIGH"; title: str = "incident"; entities: list = []; events: list = []
    predictions: list = []; reasoning: dict = {}; decision: dict = {}
@app.get("/health")
async def health(): return {"status":"ok","incidents":len(INC)}
@app.post("/api/v1/incidents")
async def create(n: NewInc, ctx=Depends(api_key_auth)):
    iid = f"INC-{uuid.uuid4().hex[:6].upper()}"
    INC[iid] = {"incident_id":iid,"severity":n.severity,"status":"OPEN","created_at":time.time(),
      "entities":n.entities,"events":n.events,"predictions":n.predictions,
      "reasoning":n.reasoning,"decision":n.decision,"actions":[],"timeline":[{"at":time.time(),"by":"system","note":"created"}]}
    bus.publish("chronos.alerts", {"incident_id":iid,**INC[iid]})
    return INC[iid]
@app.post("/api/v1/incidents/{iid}/transition")
async def trans(iid: str, to: str, ctx=Depends(api_key_auth)):
    cur = INC.get(iid)
    if not cur: return {"error":{"code":"NOT_FOUND","message":"no incident","trace_id":"-"}}
    if FLOW.index(to) < FLOW.index(cur["status"]): return {"error":{"code":"INVALID_TRANSITION","message":"backward","trace_id":"-"}}
    cur["status"]=to; cur["timeline"].append({"at":time.time(),"by":"operator","note":to})
    return cur
@app.get("/api/v1/incidents")
async def listing(ctx=Depends(api_key_auth)): return {"incidents":list(INC.values())}
@app.get("/api/v1/incidents/{iid}")
async def one(iid: str, ctx=Depends(api_key_auth)): return INC.get(iid, {"error":"not found"})
if __name__ == "__main__":
    import uvicorn; uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT","8006")))
