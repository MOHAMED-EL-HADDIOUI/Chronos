"""Distributed rate limiting: Redis INCR+EXPIRE, in-memory fallback (spec 42).
Dimensions: tenant / user / key / ip / endpoint. 429 with explicit error."""
import time
from collections import defaultdict
_MEM: dict = defaultdict(list)
async def allow(scope: str, limit: int, window_s: int = 60) -> bool:
    import os
    ru = os.getenv("REDIS_URL", "")
    if ru:
        try:
            import redis.asyncio as _r
            c = _r.from_url(ru, socket_timeout=2); k = f"rl:{scope}"
            # Atomic INCR+EXPIRE via Lua (no race can leave a TTL-less key) + TTL repair.
            n = await c.eval(
                "local n = redis.call('INCR', KEYS[1]); "
                "if n == 1 or redis.call('TTL', KEYS[1]) < 0 then "
                "redis.call('EXPIRE', KEYS[1], ARGV[1]) end; return n",
                1, k, window_s)
            await c.aclose(); return int(n) <= limit
        except Exception: pass
    now = time.time(); arr = [t for t in _MEM[scope] if now - t < window_s]
    _MEM[scope] = arr
    if len(arr) >= limit: return False
    _MEM[scope].append(now); return True
