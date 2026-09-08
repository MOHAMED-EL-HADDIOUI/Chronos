"""Kafka partition/consumer scaling matrix (spec 15/16): partitions x consumers -> throughput/lag."""
import argparse
import asyncio
import json
import time
from aiokafka import AIOKafkaProducer, AIOKafkaConsumer
from aiokafka.admin import AIOKafkaAdminClient, NewTopic
BROKERS = "127.0.0.1:9192"
async def ensure(topic, partitions):
    adm = AIOKafkaAdminClient(bootstrap_servers=BROKERS)
    await adm.start()
    try:
        try:
            await adm.create_topics([NewTopic(topic, num_partitions=partitions, replication_factor=1)])
        except Exception as e:
            print("create:", str(e)[:100])
    finally:
        await adm.stop()
async def produce(topic, n):
    p = AIOKafkaProducer(bootstrap_servers=BROKERS, linger_ms=20, compression_type="gzip")
    await p.start()
    msg = b'{"event_id":"x","t":"transaction","payload":{"amount":100}}'
    t = time.time()
    futs = [await p.send(topic, msg) for _ in range(n)]
    for f in futs:
        await f
    dt = time.time() - t
    await p.stop()
    return n / dt
async def consume(topic, group, n_consumers, total):
    got = [0]
    async def worker(i):
        c = AIOKafkaConsumer(topic, bootstrap_servers=BROKERS, group_id=group,
                             auto_offset_reset="earliest", enable_auto_commit=False,
                             max_poll_records=500)
        await c.start()
        try:
            async for m in c:
                got[0] += 1
                if got[0] >= total:
                    break
        finally:
            await c.stop()
    t = time.time()
    await asyncio.gather(*[worker(i) for i in range(n_consumers)])
    return total / (time.time() - t)
async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--partitions", type=int, default=6)
    ap.add_argument("--consumers", type=int, default=2)
    ap.add_argument("--n", type=int, default=20000)
    a = ap.parse_args()
    topic = f"scale.p{a.partitions}"
    await ensure(topic, a.partitions)
    await asyncio.sleep(2)
    pr = await produce(topic, a.n)
    cr = await consume(topic, f"g-p{a.partitions}-c{a.consumers}", a.consumers, a.n)
    rep = {"partitions": a.partitions, "consumers": a.consumers, "n": a.n,
           "produce_per_s": round(pr, 1), "consume_per_s": round(cr, 1)}
    print(json.dumps(rep, indent=2))
    open(f"reports/scale/kafka-p{a.partitions}-c{a.consumers}.json", "w").write(json.dumps(rep, indent=2))
asyncio.run(main())
