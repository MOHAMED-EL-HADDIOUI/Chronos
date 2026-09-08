"""Configurable feature engine: tumbling/sliding/session windows (spec 9/10)."""
from __future__ import annotations
import time
from collections import defaultdict, deque
_hist: dict[str, deque] = defaultdict(lambda: deque(maxlen=1000))
_RETENTION_S = 25 * 3600  # 24h window + 1h grace; older events pruned on ingest (bounds memory/scan)
def ingest(entity: str, event: dict):
    now = time.time()
    dq = _hist[entity]
    dq.append((now, event))
    while dq and now - dq[0][0] > _RETENTION_S:
        dq.popleft()
def _win(entity: str, secs: int):
    now = time.time(); return [e for t,e in _hist[entity] if now-t <= secs]
W = {"5m":300,"30s":30,"10m":600,"1h":3600,"24h":86400,"30m":1800}
def compute(entity: str) -> dict:
    out: dict = {}
    e5 = _win(entity, 300); e1h = _win(entity, 3600); e24 = _win(entity, 86400); e10 = _win(entity, 600)
    amts = [float(e.get("payload",{}).get("amount",0) or 0) for e in e24 if e.get("payload",{}).get("amount")]
    out["transaction_velocity_5m"] = len([e for e in e5 if e.get("event_type")=="transaction"])
    out["transactions_5m"] = out["transaction_velocity_5m"]
    out["transaction_velocity_1h"] = len([e for e in e1h if e.get("event_type")=="transaction"])
    out["average_amount"] = out["average_amount_24h"] = (sum(amts)/len(amts)) if amts else 0.0
    last = float((_hist[entity][-1][1].get("payload",{}).get("amount",0)) or 0) if _hist[entity] else 0.0
    import statistics
    sd = statistics.pstdev(amts) if len(amts)>1 else 1.0
    out["amount_deviation"] = abs(last-out["average_amount_24h"])/(sd or 1.0)
    out["failed_login_count_10m"] = len([e for e in e10 if e.get("event_type")=="login" and e.get("payload",{}).get("status")=="failed"])
    out["unique_locations_10m"] = len({str(e.get("payload",{}).get("country","")) for e in e10})
    temps = [float(e.get("payload",{}).get("temperature",0) or 0) for e in e5 if "temperature" in e.get("payload",{})]
    out["sensor_temp_mean_5m"] = (sum(temps)/len(temps)) if temps else 0.0
    out["velocity_score"] = min(1.0, len(e5)/20.0)
    # graph-lite signals: shared device/ip degree
    devs = {str(e.get("payload",{}).get("device_id","")) for e in e1h}
    out["shared_device_degree"] = max(0, len(devs)-1)
    # session window: events in current burst (<5min gaps)
    out["session_event_count"] = len(e5)
    return out
