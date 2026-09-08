"""Async flood benchmark: reports throughput + p50/p95 (spec 35)."""
import asyncio, time, httpx
async def main(n=500, c=10):
    async with httpx.AsyncClient() as h:
        lat=[]
        async def one(i):
            t=time.time()
            await h.post("http://localhost:8000/api/v1/events",json={"event_type":"telemetry","source":"bench","entity_id":f"b-{i%20}","payload":{}},headers={"X-API-Key":"chronos-dev-key"},timeout=15)
            lat.append((time.time()-t)*1000)
        t0=time.time(); sem=asyncio.Semaphore(c)
        async def w(i):
            async with sem: await one(i)
        await asyncio.gather(*[w(i) for i in range(n)])
        dt=time.time()-t0; lat.sort()
        print({"events":n,"seconds":round(dt,1),"per_sec":round(n/dt,1),"p50_ms":round(lat[len(lat)//2],1),"p95_ms":round(lat[int(len(lat)*0.95)],1)})
if __name__=="__main__":
    import sys; asyncio.run(main(int(sys.argv[1]) if len(sys.argv)>1 else 2000))
