import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../packages"))
"""schema-registry: versioned schemas, compat checks, evolution (spec 6/79)."""
import os
from fastapi import FastAPI, Depends
from pydantic import BaseModel
from chronos_common.rbac import require_role
app = FastAPI(title="chronos-schema-registry", version="1.0.0")
REG = {"chronos.event": {"v1": {"event_types":["transaction","login","sensor","traffic","api_log","gps","business","telemetry","firewall"]},
       "v2": {"event_types":["transaction","login","sensor","traffic","api_log","gps","business","telemetry","firewall","vision"],"added":"vision"}}}
class Reg(BaseModel):
    subject: str; version: str; schema: dict
@app.get("/health")
async def h(): return {"status":"ok","subjects":list(REG)}
@app.get("/subjects")
async def s(ctx=Depends(require_role("VIEWER","OPERATOR","ANALYST","DATA_ENGINEER","ML_ENGINEER","ADMIN"))): return {"subjects":list(REG)}
@app.get("/subjects/{s}/versions/{v}")
async def one(s: str, v: str, ctx=Depends(require_role("VIEWER","OPERATOR","ANALYST","DATA_ENGINEER","ML_ENGINEER","ADMIN"))):
    return REG.get(s,{}).get(v,{"error":"not found"})
@app.post("/subjects/{s}/compat")
async def compat(s: str, body: dict, ctx=Depends(require_role("DATA_ENGINEER","ML_ENGINEER","ADMIN"))):
    cur = set(REG.get(s,{}).get("v1",{}).get("event_types",[])); new = set(body.get("event_types",[]))
    backward = cur.issubset(new)
    return {"compatible":backward,"mode":"BACKWARD","removed":sorted(cur-new),"added":sorted(new-cur)}
if __name__=="__main__":
    import uvicorn; uvicorn.run(app,host="0.0.0.0",port=int(os.getenv("PORT","8009")))
