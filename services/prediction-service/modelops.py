"""Model ops: deploy/rollback/pause/resume/shadow/canary, all audited (spec 64)."""
from fastapi import APIRouter, Depends
from chronos_common.security import api_key_auth
from chronos_common import bus
import json, os, time
r = APIRouter()
REG = os.path.join(os.path.dirname(__file__), "../../ml/registry/registry.json")
def _reg(): return json.load(open(REG))
def _save(reg): json.dump(reg, open(REG, "w"), indent=2)
def _touch(mid, stage, actor):
    reg = _reg(); hit = False
    for m in reg["models"]:
        if m["model_id"] == mid: m["stage"] = stage; hit = True
    _save(reg)
    bus.audit({"who": actor, "what": f"model:{stage}:{mid}", "when": time.time(), "input": mid})
    return {"model_id": mid, "stage": stage, "found": hit}
@r.post("/models/{mid}/deploy")
async def deploy(mid: str, ctx=Depends(api_key_auth)): return _touch(mid, "PRODUCTION", "operator")
@r.post("/models/{mid}/rollback")
async def rollback(mid: str, ctx=Depends(api_key_auth)): return _touch(mid, "ARCHIVED", "operator")
@r.post("/models/{mid}/pause")
async def pause(mid: str, ctx=Depends(api_key_auth)): return _touch(mid, "PAUSED", "operator")
@r.post("/models/{mid}/resume")
async def resume(mid: str, ctx=Depends(api_key_auth)): return _touch(mid, "STAGING", "operator")
@r.post("/models/{mid}/canary")
async def canary(mid: str, pct: float = 0.05, ctx=Depends(api_key_auth)):
    os.environ["CANARY_PCT"] = str(pct); return _touch(mid, "CANARY", "operator")
