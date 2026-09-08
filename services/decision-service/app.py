import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../packages"))
"""decision-service: policy engine + HITL approvals (spec 18/19/51)."""
import os, time, uuid
import yaml
from fastapi import FastAPI, Depends
from pydantic import BaseModel
from chronos_common import bus
from chronos_common.security import api_key_auth
app = FastAPI(title="chronos-decision-service", version="1.0.0")
OPS = {">":lambda a,b:a>b,"<":lambda a,b:a<b,">=":lambda a,b:a>=b,"<=":lambda a,b:a<=b,"==":lambda a,b:a==b,"IN":lambda a,b:a in b}
def policies():
    with open(os.path.join(os.path.dirname(__file__),"../../config/policies.yaml")) as f:
        return yaml.safe_load(f)["policies"]
class DecReq(BaseModel):
    event: dict; prediction: dict; reasoning: dict = {}; features: dict = {}
REVIEWS: dict = {}
@app.get("/health")
async def health(): return {"status":"ok","policies":len(policies())}
@app.post("/api/v1/decisions")
async def decide(r: DecReq, ctx=Depends(api_key_auth)):
    feats = {"fraud_probability": float(r.prediction.get("probability",0)),
             "anomaly_score": float(r.prediction.get("anomaly_score",0)), **r.features}
    action, pname, nhu = "ALLOW", "default_allow", False
    for p in policies():
        conds = p.get("conditions",[])
        if all(OPS.get(c["operator"],lambda a,b:False)(float(feats.get(c["feature"],0)), float(c["value"])) for c in conds):
            action, pname, nhu = p["action"]["type"], p["name"], p.get("require_human_review",False); break
    d = {"decision_id":str(uuid.uuid4()),"trace_id":r.event.get("trace_id","-"),
         "recommendation":action,"policy":pname,"confidence":r.reasoning.get("confidence",0.5),
         "reason":r.reasoning.get("summary",""),"evidence":r.reasoning.get("evidence",[]),
         "action":action,"human_status":"PENDING" if nhu else "AUTO","created_at":time.time()}
    bus.publish("chronos.decisions", d)
    bus.audit({"who":"decision-engine","what":f"decision:{action}","when":time.time(),
               "input":r.event.get("event_id"),"prediction":r.prediction.get("prediction"),
               "decision":action,"policy":pname,"trace_id":d["trace_id"]})
    if nhu: REVIEWS[d["decision_id"]] = d
    return d
@app.post("/api/v1/decisions/{did}/review")
async def review(did: str, verdict: str = "APPROVE", reviewer: str = "analyst", ctx=Depends(api_key_auth)):
    d = REVIEWS.get(did)
    if not d: return {"error":{"code":"NOT_FOUND","message":"decision not found","trace_id":"-"}}
    d.update({"human_status":verdict,"reviewer":reviewer,"reviewed_at":time.time()})
    bus.publish("chronos.feedback", {"decision_id":did,"verdict":verdict,"reviewer":reviewer})
    bus.audit({"who":reviewer,"what":f"review:{verdict}","when":time.time(),"decision":did})
    return d
@app.get("/api/v1/decisions")
async def listing(ctx=Depends(api_key_auth)): return {"decisions":list(bus._store["chronos.decisions"])[-50:]}
if __name__ == "__main__":
    import uvicorn; uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT","8005")))
