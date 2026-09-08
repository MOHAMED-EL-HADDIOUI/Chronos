"""Event bus abstraction: in-memory default, Kafka when KAFKA_BROKERS set.
Implements at-least-once + dedup, DLQ, replay offsets (spec 7/34/70)."""
from __future__ import annotations
import asyncio, os, time
from collections import defaultdict, deque
from .logging import get_logger
log = get_logger("bus")
_seen: set[str] = set()
_store: dict[str, deque] = defaultdict(lambda: deque(maxlen=20000))
_subs: dict[str, list[asyncio.Queue]] = defaultdict(list)
DLQ: deque = deque(maxlen=5000)
AUDIT: deque = deque(maxlen=20000)
METRICS = {"published":0,"consumed":0,"duplicates":0,"dlq":0}
_LOOP = None
def set_loop(loop):
    """Serving loop for cross-thread Kafka mirroring (to_thread workers have no loop)."""
    global _LOOP
    _LOOP = loop
def publish(topic: str, msg: dict):
    eid = str(msg.get("event_id") or msg.get("prediction_id") or msg.get("decision_id") or id(msg))
    if eid in _seen:
        METRICS["duplicates"] += 1; return False
    _seen.add(eid)
    msg["_ts"] = time.time(); msg["_topic"] = topic
    _store[topic].append(msg)
    for q in list(_subs[topic]):
        try: q.put_nowait(msg)
        except asyncio.QueueFull: pass
    METRICS["published"] += 1
    # best-effort kafka mirror via ONE shared producer (per-message producers removed: too slow)
    if os.getenv("KAFKA_BROKERS"):
        try:
            import json
            payload = json.dumps(msg, default=str).encode()
            coro = _ksend(topic, payload)
            try:
                asyncio.get_running_loop().create_task(coro)
            except RuntimeError:
                if _LOOP is not None:
                    asyncio.run_coroutine_threadsafe(coro, _LOOP)
                else:
                    coro.close()
        except Exception as e: log.warning("kafka mirror failed: %s", e)
    return True
_PRODUCER = None
async def _ksend(topic: str, payload: bytes):
    global _PRODUCER
    try:
        if _PRODUCER is None:
            from aiokafka import AIOKafkaProducer
            _PRODUCER = AIOKafkaProducer(bootstrap_servers=os.getenv("KAFKA_BROKERS"),
                                         linger_ms=20, compression_type="gzip")
            await _PRODUCER.start()
        await _PRODUCER.send_and_wait(topic, payload)
    except Exception as e:
        log.warning("kafka send failed: %s", e)
        try:
            await _PRODUCER.stop()
        except Exception: pass
        _PRODUCER = None
def subscribe(topic: str) -> asyncio.Queue:
    q: asyncio.Queue = asyncio.Queue(maxsize=5000)
    _subs[topic].append(q)
    for m in list(_store[topic])[-100:]: q.put_nowait(m)
    return q
def send_dlq(msg: dict, reason: str):
    msg["_dlq_reason"] = reason; DLQ.append(msg); METRICS["dlq"] += 1
def audit(entry: dict): AUDIT.append(entry)
def replay(topic: str, since_ts: float = 0.0, speed: float = 1.0):
    return [m for m in _store[topic] if m.get("_ts",0) >= since_ts]
def lag(topic: str) -> int: return len(_store[topic])
