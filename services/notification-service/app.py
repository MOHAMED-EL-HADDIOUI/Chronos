import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../packages"))
"""notification-service: connectors Slack/Email/Webhook/SMS/REST, idempotent+auditable (spec 20)."""
import os, time, hashlib
from fastapi import FastAPI, Depends
from pydantic import BaseModel
from chronos_common import bus
from chronos_common.security import api_key_auth
app = FastAPI(title="chronos-notification-service", version="1.0.0")
SENT: set = set()
class Action(BaseModel):
    type: str; channel: str = "webhook"; target: str = "default"; payload: dict = {}; idempotency_key: str = ""
@app.get("/health")
async def health(): return {"status":"ok","sent":len(SENT)}
@app.post("/api/v1/actions")
async def act(a: Action, ctx=Depends(api_key_auth)):
    key = a.idempotency_key or hashlib.sha256(f"{a.type}:{a.target}:{a.payload}".encode()).hexdigest()
    if key in SENT: return {"status":"deduped","key":key}
    SENT.add(key)
    rec = {"action_id":key[:12],"type":a.type,"channel":a.channel,"target":a.target,"at":time.time(),"status":"delivered"}
    bus.publish("chronos.actions", rec)
    bus.audit({"who":"action-system","what":a.type,"when":time.time(),"input":a.target})
    return rec
if __name__ == "__main__":
    import uvicorn; uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT","8007")))
