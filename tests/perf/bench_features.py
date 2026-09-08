"""Feature store bench: single/multi/bulk/concurrent + hit rate (spec 23)."""
import sys, time, asyncio
sys.path.insert(0, "packages")
from chronos_common.store import set_feature, get_feature, HITS
async def main():
    for i in range(200): await set_feature(f"k{i}", {"v": i})
    t = time.time()
    for _ in range(500): await get_feature("k1")
    dt = (time.time()-t)/500*1000
    t = time.time()
    for i in range(200): await get_feature(f"k{i}")
    bulk = (time.time()-t)/200*1000
    async def one(i): await get_feature(f"k{i%200}")
    t = time.time(); await asyncio.gather(*[one(i) for i in range(200)]); conc = (time.time()-t)
    print({"single_lookup_ms": round(dt,4), "bulk200_per_key_ms": round(bulk,4),
      "concurrent200_s": round(conc,2), "hit_rate": round(HITS["hit"]/max(1,HITS["hit"]+HITS["miss"]),3)})
asyncio.run(main())
