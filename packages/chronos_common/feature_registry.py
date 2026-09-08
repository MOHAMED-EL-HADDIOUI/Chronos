"""Feature registry: definitions + versions + lineage (spec 8C)."""
from __future__ import annotations
import time
REGISTRY: dict[str, list[dict]] = {}
LINEAGE: list[dict] = []
def register(name, version="v1", entity_type="account", data_type="float", description="", owner="data", source="events", transformation=""):
    REGISTRY.setdefault(name, [])
    if any(d["version"]==version for d in REGISTRY[name]): raise ValueError("version exists")
    d = {"feature_name":name,"version":version,"entity_type":entity_type,"data_type":data_type,
         "description":description,"owner":owner,"source":source,"transformation":transformation,"timestamp":time.time()}
    REGISTRY[name].append(d); LINEAGE.append({"feature":name,"version":version,"at":time.time(),"op":"register"})
    return d
def versions(name): return REGISTRY.get(name,[])
def get(name, version="latest"):
    ds = REGISTRY.get(name,[])
    if not ds: return None
    return ds[-1] if version=="latest" else next((d for d in ds if d["version"]==version), None)
for _f,_t in [("transaction_velocity_5m","count 5m by account"),("average_amount_24h","avg amount 24h"),
  ("amount_deviation","zscore vs 24h"),("failed_login_count_10m","count failed logins"),
  ("temperature_mean_5m","avg temp 5m"),("vibration_mean_5m","avg vibration 5m"),
  ("unique_ips_10m","unique ips"),("geo_velocity","geo change rate"),("request_rate","req rate")]:
    register(_f, description=_t)
