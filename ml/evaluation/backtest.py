"""Real backtest: labeled synthetic set, model A vs B, full metric + business report (spec 35)."""
import argparse, json, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__),".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__),"../../packages"))
def dataset(n=5000, seed=99):
    sys.path.insert(0, os.path.join(os.path.dirname(__file__),"../training"))
    import train_v2
    return train_v2.gen(n, seed=seed)
def load_local(model_id):
    from inference.base import ModelLoader
    m = ModelLoader.load(model_id)
    if m is None: raise SystemExit(f"no artifact for {model_id}; run train_v2 first")
    return m
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--a",default="fraud-hgb"); ap.add_argument("--b",default="fraud-lr")
    ap.add_argument("--n",type=int,default=5000); args=ap.parse_args()
    from inference.base import ModelEvaluator
    X,y = dataset(args.n); ra, rb = load_local(args.a), load_local(args.b)
    out={}
    FP_COST, MISS_COST, PREVENT_VALUE = 25, 2000, 500  # explicit assumptions (USD)
    for tag,m in (("A:"+args.a,ra),("B:"+args.b,rb)):
        t0=__import__("time").time(); pr=m.predict_proba(X)[:,1]; dt=(__import__("time").time()-t0)/len(X)*1000
        p=(pr>=0.5).astype(int); r=ModelEvaluator.classify(y,p,pr)
        fp=int(((p==1)&(y==0)).sum()); prevented=int(((p==1)&(y==1)).sum()); missed=int(((p==0)&(y==1)).sum())
        out[tag]={**r,"latency_ms_per_event":round(dt,3),"business":{"prevented_fraud":prevented,
          "false_positives":fp,"manual_reviews":int((pr>=0.5).sum()),"automation_rate":round(float((pr<0.5).mean()),4),
          "assumptions_usd":{"prevent_value":PREVENT_VALUE,"fp_cost":FP_COST,"miss_cost":MISS_COST},
          "net_impact_usd":prevented*PREVENT_VALUE-fp*FP_COST-missed*MISS_COST}}
    print(json.dumps(out,indent=2))
if __name__=="__main__": main()
