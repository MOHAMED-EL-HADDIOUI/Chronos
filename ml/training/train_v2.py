"""Train LR + HGB classifiers and lag forecaster; versioned registry; MLflow hook (optional)."""
import os, json, time, argparse
import numpy as np
ART=os.path.join(os.path.dirname(__file__),"../artifacts"); REG=os.path.join(os.path.dirname(__file__),"../registry/registry.json")
NAMES=["v5m","v1h","avg24","dev","fails","locs","new_device","new_country"]
def gen(n=12000, seed=11):
    rng=np.random.default_rng(seed)
    burst = rng.random(n) < 0.3
    lam = np.where(burst, 14.0, 1.2)
    v5=np.array([rng.poisson(l) for l in lam]); v1h=v5*4+rng.poisson(2,n)
    avg=np.where(burst, rng.lognormal(8,.7,n), rng.lognormal(5,.8,n))
    dev=np.abs(rng.normal(0,1,n)); fails=rng.poisson(np.where(burst,.8,.2),n); locs=rng.integers(1,3,n)
    nd=(rng.random(n)<np.where(burst,.25,.05)).astype(float); nc=(rng.random(n)<np.where(burst,.2,.05)).astype(float)
    y=((v5>5)|(dev>2.2)|(fails>2)|((nd>0)&(dev>1.2))|((nc>0)&(dev>1.2))|((nd>0)&(rng.random(n)<0.6))|((nc>0)&(rng.random(n)<0.6))).astype(int)
    return np.c_[v5,v1h,avg,dev,fails,locs,nd,nc], y
def series(n=2000, seed=5):
    rng=np.random.default_rng(seed); t=np.arange(n); return 50+10*np.sin(t/50)+rng.normal(0,2,n)
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--samples",type=int,default=12000); a=ap.parse_args()
    from sklearn.linear_model import LogisticRegression
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.linear_model import Ridge
    from sklearn.model_selection import train_test_split
    import joblib
    import sys; sys.path.insert(0, os.path.join(os.path.dirname(__file__),".."))
    from inference.base import SkModel, Forecaster, ModelEvaluator
    X,y=gen(a.samples); tr,te,ytr,yte=train_test_split(X,y,test_size=.2,random_state=7)
    import hashlib as _hl, subprocess as _sp
    ds_meta={"dataset_id":"fraud-v5","dataset_version":"5.1","feature_version":"2.0","seed":11,
      "dataset_hash":_hl.sha256(X.tobytes()).hexdigest()[:16],"created":time.time()}
    try: ds_meta["commit"]=_sp.check_output(["git","rev-parse","--short","HEAD"],text=True).strip()
    except Exception: ds_meta["commit"]=None
    try: import sklearn as _sk; ds_meta["sklearn"]=_sk.__version__
    except Exception: pass
    lr=LogisticRegression(max_iter=500).fit(tr,ytr); hgb=HistGradientBoostingClassifier(random_state=7).fit(tr,ytr)
    joblib.dump(SkModel("fraud-lr","4.1.0",lr,NAMES),f"{ART}/fraud-lr-4.1.0.joblib")
    joblib.dump(SkModel("fraud-hgb","4.1.0",hgb,NAMES),f"{ART}/fraud-hgb-4.1.0.joblib")
    s=series(); L=12; Xa=np.array([s[i:i+L] for i in range(len(s)-L)]); ya=s[L:]
    fc=Ridge().fit(Xa,ya); joblib.dump(Forecaster("demand-forecast","1.0.0",fc,L),f"{ART}/demand-forecast-1.0.0.joblib")
    m=ModelEvaluator.classify(yte, hgb.predict(te), hgb.predict_proba(te)[:,1])
    try:
        import mlflow
        mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI","sqlite:///mlflow.db"))
        with mlflow.start_run(run_name="fraud-hgb-4.1.0"):
            mlflow.log_params({"model":"hgb","samples":a.samples,"features":"v2"});
            mlflow.log_metrics({k:v for k,v in m.items() if isinstance(v,(int,float))})
    except Exception as e: print(f"mlflow skipped: {e}")
    reg=json.load(open(REG)); reg["models"]=[x for x in reg["models"] if x["model_id"] not in ("fraud-lr","fraud-hgb","demand-forecast")]
    reg["models"] += [{"model_id":"fraud-hgb","version":"4.1.0","algorithm":"HistGradientBoosting","metrics":m,"stage":"CANARY","artifact_uri":"ml/artifacts/fraud-hgb-4.1.0.joblib","training_timestamp":time.time(),"dataset":ds_meta},
      {"model_id":"fraud-lr","version":"4.1.0","algorithm":"LogisticRegression","metrics":m,"stage":"SHADOW","artifact_uri":"ml/artifacts/fraud-lr-4.1.0.joblib","training_timestamp":time.time()},
      {"model_id":"demand-forecast","version":"1.0.0","algorithm":"Ridge-lag","metrics":{},"stage":"STAGING","artifact_uri":"ml/artifacts/demand-forecast-1.0.0.joblib","training_timestamp":time.time()}]
    json.dump(reg,open(REG,"w"),indent=2); print(json.dumps(m,indent=2))
if __name__=="__main__": main()
