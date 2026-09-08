import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../packages"))
"""feature-service: online/offline features, point-in-time lookup (spec 10/11)."""
import os
from fastapi import FastAPI, Depends
from chronos_common import bus
from chronos_common.feature_engine import compute
from chronos_common.store import set_feature, get_feature_vector
from chronos_common.security import api_key_auth
app = FastAPI(title="chronos-feature-service", version="1.0.0")
@app.get("/health")
async def health(): return {"status":"ok","service":"feature-service"}
@app.get("/api/v1/features/{entity}")
async def feats(entity: str, ctx=Depends(api_key_auth)):
    fv = compute(entity)
    for k,v in fv.items(): await set_feature(f"{entity}:{k}", {"value":v})
    bus.publish("chronos.features", {"entity_id":entity,"features":fv})
    return {"entity_id":entity,"features":fv}
@app.get("/api/v1/features/{entity}/point-in-time")
async def pit(entity: str, names: str = "", ctx=Depends(api_key_auth)):
    return {"entity_id":entity,"vector": await get_feature_vector(entity, [n for n in names.split(',') if n])}
@app.post("/api/v1/features/register")
async def reg(body: dict, ctx=Depends(api_key_auth)):
    from chronos_common.feature_registry import register
    return register(body["name"], body.get("version","v1"), body.get("entity_type","account"),
      body.get("data_type","float"), body.get("description",""), body.get("owner","data"),
      body.get("source","events"), body.get("transformation",""))
@app.get("/api/v1/features/definitions/{name}")
async def defi(name: str, ctx=Depends(api_key_auth)):
    from chronos_common.feature_registry import versions
    return {"name":name,"versions":versions(name)}
@app.get("/api/v1/features/definitions/{name}/versions")
async def vers(name: str, ctx=Depends(api_key_auth)):
    from chronos_common.feature_registry import versions
    return {"name":name,"versions":[v["version"] for v in versions(name)]}
if __name__ == "__main__":
    import uvicorn; uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT","8002")))
