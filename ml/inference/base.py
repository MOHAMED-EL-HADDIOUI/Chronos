"""Model interface + loader/registry/router/evaluator/monitor (spec 11/14/15/16)."""
from __future__ import annotations
import glob, os, time
ART = os.path.join(os.path.dirname(__file__),"../artifacts")
class ChronosModel:
    model_id="?"; version="?"
    def predict(self, X): raise NotImplementedError
    def predict_proba(self, X): raise NotImplementedError
    def explain(self, x, names): return []
    def metadata(self): return {"model_id":self.model_id,"version":self.version}
class SkModel(ChronosModel):
    def __init__(self, model_id, version, est, names):
        self.model_id=model_id; self.version=version; self.est=est; self.names=names
    def predict(self, X): return self.est.predict(X)
    def predict_proba(self, X): return self.est.predict_proba(X)
    def explain(self, x, names=None):
        names = names or self.names
        try:
            imp = getattr(self.est, "feature_importances_", None)
            if imp is None: imp = abs(getattr(self.est, "coef_")[0])
            order = sorted(range(len(names)), key=lambda i: -float(imp[i]))[:4]
            return [{"type":"feature","name":names[i],"value":round(float(x[i]),3)} for i in order]
        except Exception:
            order = sorted(range(len(names)), key=lambda i: -abs(float(x[i])))[:4]
            return [{"type":"feature","name":names[i],"value":round(float(x[i]),3)} for i in order]
    def metadata(self): return {"model_id":self.model_id,"version":self.version,"features":self.names}
class Forecaster(ChronosModel):
    def __init__(self, model_id, version, est, lag=12):
        self.model_id=model_id; self.version=version; self.est=est; self.lag=lag
    def predict(self, X): return self.est.predict(X)
    def predict_proba(self, X):
        import numpy as np; p=np.clip(self.predict(X),0,1); return np.c_[1-p,p]
    def explain(self, x, names=None): return [{"type":"trend","name":"lag_mean","value":round(float(sum(x)/len(x)),3)}]
class ModelLoader:
    @staticmethod
    def load(model_id, version="latest"):
        import joblib
        cands = sorted(glob.glob(f"{ART}/{model_id}*.joblib"))
        if not cands: return None
        path = cands[-1] if version=="latest" else next((c for c in cands if version in c), cands[-1])
        return joblib.load(path)
class ModelRouter:
    """canary split + shadow compare. Shadow never influences decisions."""
    def __init__(self, primary, challenger=None, canary_pct=0.0, shadow=None):
        self.primary=primary; self.challenger=challenger; self.canary_pct=canary_pct; self.shadow=shadow
        self.shadow_log: list = []
    def route(self, key=""):
        if self.challenger and (hash(key)%100) < self.canary_pct*100: return self.challenger, True
        return self.primary, False
    def observe_shadow(self, prod_p, x):
        if not self.shadow: return None
        try:
            sp = float(self.shadow.predict_proba([x])[0][1])
            rec = {"prod":round(prod_p,4),"shadow":round(sp,4),"disagree":abs(prod_p-sp)>0.2,"at":time.time()}
            self.shadow_log.append(rec); self.shadow_log=self.shadow_log[-500:]; return rec
        except Exception: return None
class ModelEvaluator:
    @staticmethod
    def classify(y, p, pr):
        from sklearn.metrics import precision_score, recall_score, f1_score, roc_auc_score, average_precision_score, confusion_matrix
        return {"precision":round(float(precision_score(y,p,zero_division=0)),4),
          "recall":round(float(recall_score(y,p,zero_division=0)),4),"f1":round(float(f1_score(y,p,zero_division=0)),4),
          "roc_auc":round(float(roc_auc_score(y,pr)),4),"pr_auc":round(float(average_precision_score(y,pr)),4),
          "confusion":confusion_matrix(y,p).tolist()}
    @staticmethod
    def latency(samples: list): 
        s=sorted(samples); return {"p50":round(s[len(s)//2],2),"p95":round(s[int(len(s)*0.95)],2),"p99":round(s[int(len(s)*0.99)],2)}
class ModelMonitor:
    @staticmethod
    def ks(a: list, b: list) -> float:
        import bisect
        sa, sb = sorted(a), sorted(b); na, nb = len(sa), len(sb); d = 0.0
        for v in sorted(set(sa) | set(sb)):
            d = max(d, abs(bisect.bisect_right(sa, v) / na - bisect.bisect_right(sb, v) / nb))
        return round(d, 4)
