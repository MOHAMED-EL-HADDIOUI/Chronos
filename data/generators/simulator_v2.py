"""Simulator v2: domains + burst phases baseline->spike->anomaly->recovery (spec 36)."""
import argparse, asyncio, random, time, httpx
def fraud_evt(phase):
    amt = random.lognormvariate(5,1) if phase in ("baseline","recovery") else random.uniform(3000,20000)
    fraud = phase=="anomaly" or (phase=="spike" and random.random()<0.3)
    ent=f"acc-{random.randint(1,200)}"
    return {"event_type":"transaction","source":"payments","entity_id":ent,"payload":{"amount":round(amt,2),"currency":"MAD",
      "device_id":f"d-{random.randint(1,99)}","account_id":ent,"new_device":fraud,"new_country":fraud and random.random()<0.5}}
def iot_evt(phase):
    drift = 0 if phase=="baseline" else (10 if phase=="spike" else (30 if phase=="anomaly" else 3))
    ent=f"sens-{random.randint(1,50)}"
    return {"event_type":"sensor","source":"iot","entity_id":ent,"payload":{"sensor_id":ent,
      "temperature":round(random.gauss(65+drift,5),1),"vibration":round(random.gauss(0.2+drift/100,0.1),3),
      "pressure":round(random.gauss(101+drift,3),1)}}
def cyber_evt(phase):
    burst = phase in ("spike","anomaly")
    ent=f"u-{random.randint(1,300)}"
    return {"event_type":"login","source":"auth","entity_id":ent,"payload":{"user_id":ent,
      "status":"failed" if (burst and random.random()<0.7) else "ok","ip":f"10.0.{random.randint(0,9 if not burst else 40)}.{random.randint(1,254)}",
      "device_id":f"d-{random.randint(1,99)}"}}
def city_evt(phase):
    slow = phase in ("spike","anomaly")
    return {"event_type":"traffic","source":"smart-city","entity_id":f"seg-{random.randint(1,20)}",
      "payload":{"speed":round(random.gauss(15 if slow else 50,8),1)}}
GENS={"fraud":fraud_evt,"iot":iot_evt,"cybersecurity":cyber_evt,"smart-city":city_evt,
      "logistics":city_evt,"generic":fraud_evt}
async def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--domain",default="fraud"); ap.add_argument("--rate",type=int,default=200)
    ap.add_argument("--duration",default="1m"); ap.add_argument("--anomaly-rate",type=float,default=0.03)
    ap.add_argument("--url",default="http://localhost:8000"); a=ap.parse_args()
    secs={"s":1,"m":60}[a.duration[-1]]*int(a.duration[:-1]); g=GENS.get(a.domain,fraud_evt)
    phases=["baseline","spike","anomaly","recovery"]; per=max(1,secs//4)
    async with httpx.AsyncClient() as c:
        t0=time.time(); sent=0
        while time.time()-t0<secs:
            ph=phases[min(3,int((time.time()-t0)//per))]
            for _ in range(a.rate//10):
                try: await c.post(f"{a.url}/api/v1/events",json=g(ph),headers={"X-API-Key":"chronos-dev-key"},timeout=10); sent+=1
                except Exception as e: print("send fail",e)
            await asyncio.sleep(0.1)
        print(f"domain={a.domain} sent={sent} in {time.time()-t0:.0f}s phases={phases}")
if __name__=="__main__": asyncio.run(main())
