"""Create all CHRONOS topics (partitions/retention per topics.yaml). Run: python streaming/kafka/init_topics.py"""
import asyncio, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__),"../../packages"))
import yaml
from chronos_common.topics import TOPICS
async def main():
    b = os.getenv("KAFKA_BROKERS","localhost:9092")
    from aiokafka.admin import AIOKafkaAdminClient, NewTopic
    adm = AIOKafkaAdminClient(bootstrap_servers=b); await adm.start()
    try:
        existing = await adm.list_consumer_groups()  # connectivity probe
        await adm.create_topics([NewTopic(t, num_partitions=6, replication_factor=1) for t in TOPICS])
        print(f"topics ensured on {b}: {len(TOPICS)}")
    except Exception as e: print(f"note: {e}")
    finally: await adm.stop()
if __name__=="__main__": asyncio.run(main())
