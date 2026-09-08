"""Retry w/ backoff + circuit breaker + timeouts (spec 31)."""
import asyncio, time
async def retry(fn, attempts=3, base=0.2, timeout=8):
    last=None
    for i in range(attempts):
        try: return await asyncio.wait_for(fn(), timeout)
        except Exception as e:
            last=e; await asyncio.sleep(base*2**i)
    raise last
class Breaker:
    def __init__(self, fails=3, reset_s=30): self.fails=fails; self.reset=reset_s; self.n=0; self.open_until=0
    async def call(self, fn):
        if time.time()<self.open_until: raise RuntimeError("circuit-open")
        try: r=await fn(); self.n=0; return r
        except Exception as e:
            self.n+=1
            if self.n>=self.fails: self.open_until=time.time()+self.reset
            raise e
