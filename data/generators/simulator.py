"""chronos-simulator: realistic multi-domain events + anomaly injection (spec 48)."""
import argparse, asyncio, random, time, httpx
SOURCES = [("transaction","payments"),("login","auth"),("sensor","iot"),("traffic","smart-city"),("api_log","gateway")]
def one(fraud_rate=0.02, anomaly_rate=0.05):
    fraud = random.random() < fraud_rate
    t,s = random.choice(SOURCES)
    ent = f"acc-{random.randint(1,200)}"
    p = {}
    if t=="transaction": p={"amount":round(random.lognormvariate(5,1) if not fraud else random.uniform(5000,20000),2),"currency":"MAD","merchant":f"m-{random.randint(1,50)}","country": random.choice(["MA","MA","MA","ES","FR"] if not fraud else ["NG","RU","BR"]),"device_id":f"d-{random.randint(1,99)}","account_id":ent,"new_device":fraud,"new_country":fraud}
    elif t=="login": p={"user_id":ent,"status":"failed" if fraud else "ok","ip":f"10.0.{random.randint(0,9)}.{random.randint(1,254)}"}
    elif t=="sensor": p={"sensor_id":ent,"temperature":round(random.gauss(65,5) if not fraud else random.gauss(95,8),1),"vibration":round(random.random(),3)}
    elif t=="traffic": p={"segment":f"s-{random.randint(1,20)}","speed":round(random.gauss(50,10) if not fraud else random.gauss(8,4),1)}
    else: p={"endpoint":"/api/pay","status":500 if fraud else 200}
    return {"event_type":t,"source":s,"entity_id":ent,"payload":p}
async def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--events",type=int,default=1000); ap.add_argument("--rate",type=int,default=100)
    ap.add_argument("--fraud-rate",type=float,default=0.02); ap.add_argument("--anomaly-rate",type=float,default=0.05)
    ap.add_argument("--url",default="http://localhost:8000"); a=ap.parse_args()
    async with httpx.AsyncClient() as c:
        sent=0; t0=time.time()
        for i in range(a.events):
            try: await c.post(f"{a.url}/api/v1/events", json=one(a.fraud_rate,a.anomaly_rate), headers={"X-API-Key":"chronos-dev-key"}, timeout=10)
            except Exception as e: print("send fail", e)
            sent+=1
            if sent%a.rate==0: await asyncio.sleep(1)
        print(f"sent {sent} in {time.time()-t0:.1f}s")
if __name__=="__main__": asyncio.run(main())
