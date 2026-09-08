"""Tiered benchmark 100/1k/5k/10k (+report)."""
import asyncio, sys
sys.path.insert(0,"tests/load")
from bench import main as _one
async def tiers():
    import time
    rep={}
    for n in (100,1000,5000,10000):
        print(f"--- tier {n}/s x10s ---"); t0=time.time()
        await _one(n=min(n*10,20000), c=50); rep[n]=round(time.time()-t0,1)
    print("TIERS:",rep)
if __name__=="__main__": asyncio.run(tiers())
