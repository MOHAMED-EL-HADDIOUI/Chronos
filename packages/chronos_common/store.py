"""Online feature store: dict default, Redis when REDIS_URL set (spec 11).
Local LRU read-through cache (TTL 60 s, 2000 entries) in front of Redis (spec 23/28)."""
from __future__ import annotations
import json, os, time
from collections import OrderedDict
_mem: dict[str, tuple] = {}
_LRU: OrderedDict = OrderedDict(); _LRU_TTL = int(os.getenv("FEATURE_CACHE_TTL", "60")); _LRU_MAX = 2000
HITS = {"hit": 0, "miss": 0}
_r = None
def _redis():
    global _r
    if _r is None and os.getenv("REDIS_URL"):
        try:
            import redis.asyncio as redis
            _r = redis.from_url(os.getenv("REDIS_URL"))
        except Exception: _r = False
    return _r if _r else None
async def set_feature(key: str, value: dict, ttl: int = 3600):
    r = _redis()
    if r:
        import json as j; await r.setex(f"fx:{key}", ttl, j.dumps(value, default=str))
    else: _mem[f"fx:{key}"] = (value, time.time()+ttl)
async def get_feature(key: str):
    now = time.time()
    if key in _LRU:
        val, exp = _LRU.pop(key)
        if exp > now: _LRU[key] = (val, exp); HITS["hit"] += 1; return val
    HITS["miss"] += 1
    r = _redis()
    if r:
        v = await r.get(f"fx:{key}")
        val = json.loads(v) if v else None
    else:
        v = _mem.get(f"fx:{key}")
        val = None
        if v:
            vv, exp = v
            val = vv if exp > now else None
    if val is not None:
        _LRU[key] = (val, now + _LRU_TTL)
        if len(_LRU) > _LRU_MAX: _LRU.popitem(last=False)
    return val
async def get_feature_vector(entity: str, names: list[str]):
    out = {}
    for n in names: out[n] = await get_feature(f"{entity}:{n}")
    return out
