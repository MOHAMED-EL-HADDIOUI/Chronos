"""Data/prediction/feature drift via binned PSI + thresholds (spec 40)."""
import json, math
BASE = {"velocity":[0.5,0.3,0.15,0.05],"amount":[0.6,0.25,0.1,0.05]}
def psi(expected, actual):
    s=0.0
    for e,a in zip(expected,actual):
        e,a=max(e,1e-4),max(a,1e-4); s+=(a-e)*math.log(a/e)
    return round(s,4)
def check(current: dict) -> dict:
    out={}
    for f,exp in BASE.items():
        act=current.get(f,exp); v=psi(exp,act)
        out[f]={"psi":v,"drift":v>0.25}
    out["alert"]=any(x["drift"] for x in out.values())
    return out
if __name__=="__main__": print(json.dumps(check({}),indent=2))
