"""Train anomaly + fraud models on synthetic data; register artifacts (spec 12/13/42)."""
import os, json, time, argparse
import numpy as np
ART = os.path.join(os.path.dirname(__file__),"../artifacts"); REG = os.path.join(os.path.dirname(__file__),"../registry/registry.json")
os.makedirs(ART, exist_ok=True); os.makedirs(os.path.dirname(REG), exist_ok=True)
def gen(n=20000, fraud_rate=0.05, seed=7):
    rng = np.random.default_rng(seed)
    vel5 = rng.poisson(1.2, n); vel1h = vel5*4 + rng.poisson(2,n)
    avg = rng.lognormal(5, 0.8, n); dev = np.abs(rng.normal(0,1,n))
    fails = rng.poisson(0.2,n); locs = rng.integers(1,3,n)
    y = ((vel5>5)|(dev>2.5)|(fails>2)).astype(int)
    flip = rng.random(n) < fraud_rate/2; y = np.where(flip, 1-y, y)
    X = np.c_[vel5, vel1h, avg, dev, fails, locs]
    return X, y
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--samples",type=int,default=20000); a=ap.parse_args()
    from sklearn.ensemble import RandomForestClassifier, IsolationForest
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score
    import joblib
    X,y = gen(a.samples)
    tr,te,ytr,yte = train_test_split(X,y,test_size=0.2,random_state=7)
    rf = RandomForestClassifier(n_estimators=100, random_state=7, n_jobs=-1).fit(tr,ytr)
    p = rf.predict(te); pr = rf.predict_proba(te)[:,1]
    m = {"accuracy":round(float(accuracy_score(yte,p)),4),"precision":round(float(precision_score(yte,p)),4),
         "recall":round(float(recall_score(yte,p)),4),"f1":round(float(f1_score(yte,p)),4),
         "roc_auc":round(float(roc_auc_score(yte,pr)),4)}
    iso = IsolationForest(n_estimators=100, random_state=7).fit(tr)
    joblib.dump(rf, f"{ART}/fraud_rf.joblib"); joblib.dump(iso, f"{ART}/anomaly_iforest.joblib")
    reg = {"models":[{"model_id":"fraud-detector","version":"3.2.1","algorithm":"RandomForest",
      "metrics":m,"hyperparameters":{"n_estimators":100},"training_timestamp":time.time(),
      "artifact_uri":"ml/artifacts/fraud_rf.joblib","stage":"PRODUCTION"}]}
    json.dump(reg, open(REG,"w"), indent=2)
    print(json.dumps(m, indent=2))
if __name__=="__main__": main()
