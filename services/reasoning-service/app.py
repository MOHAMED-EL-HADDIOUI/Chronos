import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../packages"))
"""reasoning-service: LLM reasoning + guardrails, deterministic fallback (spec 16/17/52)."""
import os, time
from fastapi import FastAPI, Depends
from pydantic import BaseModel
from chronos_common.security import api_key_auth
from chronos_common.pii import mask_pii
app = FastAPI(title="chronos-reasoning-service", version="1.0.0")
class ReasonReq(BaseModel):
    event: dict; features: dict = {}; prediction: dict = {}; context: dict = {}
@app.get("/health")
async def health(): return {"status":"ok","provider":os.getenv("LLM_PROVIDER","fallback")}
def fallback(ev, fv, pr) -> dict:
    prob = float(pr.get("probability",0)); evd=[]; acts=[]
    if fv.get("transaction_velocity_5m",0)>5: evd.append("abnormal transaction velocity")
    if fv.get("amount_deviation",0)>2: evd.append("unusual transaction amount")
    if ev.get("payload",{}).get("new_device"): evd.append("new device")
    if ev.get("payload",{}).get("new_country"): evd.append("unusual location")
    if fv.get("failed_login_count_10m",0)>2: evd.append("recent failed logins")
    risk = "HIGH" if prob>=0.7 else ("MEDIUM" if prob>=0.4 else "LOW")
    if risk=="HIGH": acts=["CREATE_INCIDENT","NOTIFY_SOC","STEP_UP_AUTH"]
    elif risk=="MEDIUM": acts=["REVIEW","NOTIFY_ANALYST"]
    else: acts=["ALLOW"]
    return {"risk_assessment":risk,"summary":mask_pii(f"Deterministic assessment: {risk} risk from {len(evd)} evidence signals."),
      "evidence":evd,"recommended_actions":acts,"confidence":round(min(0.95,0.5+prob/2),2),
      "requires_human_review":risk in ("HIGH","MEDIUM"),"citations":["policy:high_risk_review","runbook:fraud"]}
@app.post("/api/v1/reason")
async def reason(r: ReasonReq, ctx=Depends(api_key_auth)):
    t0=time.time()
    out = None
    try:
        from chronos_common.llm import generate as _gen
        from chronos_common.rag import retrieve as _ret
        ctx_docs = _ret(f"{r.event.get('event_type','')} {' '.join(map(str,r.features.values()))}", k=3)
        out = await _gen(r.event, r.features, r.prediction, ctx_docs)
        if out: out["citations"] = [c["id"] for c in ctx_docs]; out["provider"] = "llm"
    except Exception: out = None
    if not out: out = fallback(r.event, r.features, r.prediction); out["provider"] = "deterministic-fallback"
    out["latency_ms"]=round((time.time()-t0)*1000,2); out["trace_id"]=r.event.get("trace_id","-")
    return out
if __name__ == "__main__":
    import uvicorn; uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT","8004")))
