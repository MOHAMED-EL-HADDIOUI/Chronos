"""Full-system demo with MEASURED throughput (spec 90): fraud/cyber/IoT -> fast decisions -> incidents."""
import asyncio, httpx, random, time
DOMS = ["fraud", "iot", "cybersecurity"]
async def main(n=2000):
    async with httpx.AsyncClient(timeout=30) as h:
        t = time.time(); ok = hi = 0
        for i in range(n):
            d = random.choice(DOMS)
            if d == "fraud":
                ent = f"fraud-acc-{i % 100}"
                body = {"event_type": "transaction", "source": "payments", "entity_id": ent,
                        "payload": {"amount": 9000 if i % 20 == 19 else 120, "new_device": i % 20 == 19}}
            elif d == "iot":
                ent = f"iot-sens-{i % 100}"
                body = {"event_type": "sensor", "source": "iot", "entity_id": ent,
                        "payload": {"temperature": 99 if i % 25 == 24 else 65}}
            else:
                ent = f"cyber-u-{i % 100}"
                body = {"event_type": "login", "source": "auth", "entity_id": ent,
                        "payload": {"status": "failed" if i % 15 == 14 else "ok"}}
            try:
                r = await h.post("http://localhost:8000/api/v1/events?mode=fast", json=body,
                                 headers={"X-API-Key": "chronos-dev-key"})
                if r.status_code == 200:
                    ok += 1; b = r.json()
                    if b["decision"]["action"] in ("BLOCK", "REVIEW", "CREATE_INCIDENT"): hi += 1
            except Exception: pass
        dt = time.time() - t
        print(f"MEASURED: {ok}/{n} ok in {dt:.1f}s = {ok/dt:.1f}/s, high-risk decisions: {hi}")
asyncio.run(main())
