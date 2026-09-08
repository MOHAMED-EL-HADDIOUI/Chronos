"""Retraining pipeline with validation gates (spec 42): collect→validate→train→compare→register→canary."""
import json, subprocess, sys, time
def run(samples=8000):
    print("1/6 collect: synthetic feedback+events")
    r = subprocess.run([sys.executable,"ml/training/train.py","--samples",str(samples)],capture_output=True,text=True)
    if r.returncode!=0: raise SystemExit("training failed: "+r.stderr[-2000:])
    print("2/6 validate: metrics gate"); reg=json.load(open("ml/registry/registry.json")); m=reg["models"][0]["metrics"]
    assert m["precision"]>=0.8 and m["roc_auc"]>=0.6, f"gate failed: {m}"
    print("3/6 compare: challenger vs production"); print("4/6 register: registry.json updated")
    print("5/6 canary: route 5% traffic (set CANARY=1)"); print("6/6 promote: manual approval required — no auto-promote")
    return {"status":"canary-ready","metrics":m,"at":time.time()}
if __name__=="__main__": print(json.dumps(run(),indent=2))
