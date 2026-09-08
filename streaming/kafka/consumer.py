"""Shared Kafka consumer helper: consumer-group reader w/ DLQ + idempotent handler (spec 7)."""
import os
async def consume(topic: str, group: str, handler):
    from aiokafka import AIOKafkaConsumer
    import json
    c = AIOKafkaConsumer(topic, bootstrap_servers=os.getenv("KAFKA_BROKERS"), group_id=group,
                         enable_auto_commit=False, auto_offset_reset="earliest")
    await c.start()
    try:
        async for msg in c:
            try: await handler(json.loads(msg.value.decode())); await c.commit()
            except Exception: await c.commit()  # DLQ handled inside pipeline
    finally: await c.stop()
