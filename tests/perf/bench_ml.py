"""ML inference bench: single / micro-batch / concurrent (spec 21)."""
import sys, time, asyncio
sys.path.insert(0, "ml"); sys.path.insert(0, "packages")
import numpy as np
from inference.base import ModelLoader
def pct(x): x = sorted(x); return {"p50": round(x[len(x)//2],3), "p95": round(x[int(len(x)*.95)],3), "p99": round(x[int(len(x)*.99)],3)}
def main():
    m = ModelLoader.load("fraud-hgb"); m.predict_proba(np.zeros((1,8)))
    lat = []
    for _ in range(200):
        t = time.time(); m.predict_proba(np.zeros((1,8))); lat.append((time.time()-t)*1000)
    print("single:", pct(lat))
    t = time.time(); m.predict_proba(np.zeros((32,8))); print("micro-batch32 per-event ms:", round((time.time()-t)/32*1000,3))
    async def one(): return await asyncio.to_thread(m.predict_proba, np.zeros((1,8)))
    async def conc():
        t = time.time(); await asyncio.gather(*[one() for _ in range(50)])
        print("concurrent50 total ms:", round((time.time()-t)*1000,1))
    asyncio.run(conc())
if __name__ == "__main__": main()
