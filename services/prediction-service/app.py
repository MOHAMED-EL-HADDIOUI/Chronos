import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../packages"))
"""prediction-service: model routing, real-time/batch inference, explain (spec 12/14/15)."""
import os, time, uuid, glob
from fastapi import FastAPI, Depends
from pydantic import BaseModel
from chronos_common import bus
from chronos_common.feature_engine import compute
from chronos_common.security import api_key_auth
app = FastAPI(title="chronos-prediction-service", version="1.0.0")
import importlib.util as _ilu
_sp = _ilu.spec_from_file_location("modelops", os.path.join(os.path.dirname(__file__),"modelops.py"))
_mo = _ilu.module_from_spec(_sp); _sp.loader.exec_module(_mo)
app.include_router(_mo.r)
_MODELS: dict = {}
def load_models():
    import joblib
    for f in glob.glob(os.path.join(os.path.dirname(__file__),"../../ml/artifacts/*.joblib")):
        try: _MODELS[os.path.basename(f).replace(".joblib","")] = joblib.load(f)
        except Exception: pass
load_models()
class PredReq(BaseModel):
    entity_id: str; event_type: str = "transaction"; payload: dict = {}
@app.get("/health")
async def health(): return {"status":"ok","models":sorted(_MODELS) or ["heuristic-fallback"]}
@app.get("/models")
async def models(ctx=Depends(api_key_auth)):
    import json
    try: reg = json.load(open(os.path.join(os.path.dirname(__file__),"../../ml/registry/registry.json")))
    except Exception: reg = {"models":[]}
    return reg
def heuristic(fv: dict, payload: dict):
    score = 0.05 + 0.25*fv.get("velocity_score",0) + min(0.4, fv.get("amount_deviation",0)/8.0)
    if payload.get("new_device"): score += 0.20
    if payload.get("new_country"): score += 0.20
    return max(0.0, min(0.99, score))
@app.post("/predict")
async def predict(r: PredReq, ctx=Depends(api_key_auth)):
    t0=time.time(); fv = compute(r.entity_id)
    prob = heuristic(fv, r.payload); model, ver = "fraud-detector", "heuristic-1.0"
    if "fraud_rf" in _MODELS:
        try:
            import numpy as np
            X = np.array([[fv.get("transaction_velocity_5m",0),fv.get("transaction_velocity_1h",0),
                           fv.get("average_amount_24h",0),fv.get("amount_deviation",0),
                           fv.get("failed_login_count_10m",0),fv.get("unique_locations_10m",0)]])
            prob = float(_MODELS["fraud_rf"].predict_proba(X)[0][1]); model,ver="fraud-detector","3.2.1"
        except Exception: pass
    anom = heuristic(fv, r.payload)*0.9 + 0.05
    out = {"prediction_id":str(uuid.uuid4()),"model":model,"model_version":ver,
           "prediction":"high_risk" if prob>0.7 else ("medium_risk" if prob>0.4 else "low_risk"),
           "probability":round(prob,4),"anomaly_score":round(anom,4),
           "latency_ms":round((time.time()-t0)*1000,2),
           "explanation":{"factors":[
             f"velocity_5m={fv.get('transaction_velocity_5m')}",
             f"amount_dev={round(fv.get('amount_deviation',0),2)}",
             f"unique_loc_10m={fv.get('unique_locations_10m')}",
             f"failed_logins={fv.get('failed_login_count_10m')}"]}}
    bus.publish("chronos.predictions", out)
    if anom>0.5: bus.publish("chronos.anomalies", out)
    return out
@app.post("/predict/batch")
async def batch(items: list[PredReq], ctx=Depends(api_key_auth)): return {"results":[await predict(i,ctx) for i in items]}
if __name__ == "__main__":
    import uvicorn; uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT","8003")))
