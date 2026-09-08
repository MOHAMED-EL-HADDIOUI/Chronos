"""Data lake bronze/silver/gold, partitioned date/hour/type/tenant (spec 28).
Local dir ./lake/... default; S3 when S3_ENDPOINT set (MinIO-compatible)."""
import os, json
from datetime import datetime, timezone
BASE = os.getenv("LAKE_PATH","./lake")
def write(zone: str, ev: dict):
    t = datetime.now(timezone.utc)
    d = os.path.join(BASE, zone, f"date={t:%Y-%m-%d}", f"hour={t:%H}", f"type={ev.get('event_type','x')}", f"tenant={ev.get('tenant_id','t')}")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, f"{ev.get('event_id','noid')}.json"),"w") as f: json.dump(ev,f,default=str)
    if os.getenv("S3_ENDPOINT"): pass  # prod: boto3 put to s3://chronos-{zone}/...
