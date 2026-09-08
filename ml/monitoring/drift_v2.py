"""Drift v2: PSI + KS + prediction drift + alert catalogue."""
from base import ModelMonitor
import math
ALERTS = []
def psi(exp, act):
    s=0.0
    for e,a in zip(exp,act): e,a=max(e,1e-4),max(a,1e-4); s+=(a-e)*math.log(a/e)
    return round(s,4)
def check(features: dict, baseline_feats: dict, pred_hist: list, pred_base: list):
    out={"features":{},"prediction":{},"alerts":[]}
    for f,exp in baseline_feats.items():
        act=features.get(f,exp); v=psi(exp,act)
        out["features"][f]={"psi":v,"drift":v>0.25}
        if v>0.25: out["alerts"].append("FEATURE_ANOMALY:"+f)
    if pred_hist and pred_base:
        import numpy as np
        bins=np.histogram(pred_base,bins=5,range=(0,1))[0]; cur=np.histogram(pred_hist,bins=5,range=(0,1))[0]
        n,m=cur.sum() or 1, bins.sum() or 1
        v=psi((bins/m).tolist(),(cur/n).tolist())
        ks=ModelMonitor.ks((bins/m).tolist(),(cur/n).tolist())
        out["prediction"]={"psi":v,"ks":ks,"drift":v>0.25 or ks>0.3}
        if v>0.25: out["alerts"].append("DRIFT_DETECTED:prediction")
    if any(x.get("drift") for x in out["features"].values()): out["alerts"].append("MODEL_DEGRADED:review")
    ALERTS.extend(out["alerts"]); return out
