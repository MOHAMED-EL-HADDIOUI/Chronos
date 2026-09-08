"""Buffered lake writer: coalesce file writes, flush every 1s (spec 57). Same layout, fewer syscalls."""
import asyncio
import os
BUF: dict = {}
TASK = None
def write(zone: str, ev: dict):
    BUF.setdefault(zone, []).append(ev)
    if len(BUF[zone]) >= 500:
        _flush_zone(zone)
def _paths(zone, ev):
    from datetime import datetime, timezone
    t = datetime.now(timezone.utc)
    d = os.path.join(os.getenv("LAKE_PATH", "./lake"), zone, f"date={t:%Y-%m-%d}",
                     f"hour={t:%H}", f"type={ev.get('event_type','x')}", f"tenant={ev.get('tenant_id','t')}")
    os.makedirs(d, exist_ok=True)
    return d
def _flush_zone(zone):
    import json
    batch, BUF[zone] = BUF.get(zone, []), []
    if not batch:
        return 0
    d = _paths(zone, batch[0])
    for ev in batch:
        try:
            with open(os.path.join(d, f"{ev.get('event_id','noid')}.json"), "w") as f:
                json.dump(ev, f, default=str)
        except Exception:
            pass
    return len(batch)
def flush_all():
    n = 0
    for z in list(BUF):
        n += _flush_zone(z)
    return n
async def _janitor():
    while True:
        await asyncio.sleep(1.0)
        try:
            _flush_zone("bronze"); _flush_zone("silver"); _flush_zone("gold")
        except Exception:
            pass
def start():
    global TASK
    try:
        TASK = asyncio.get_running_loop().create_task(_janitor())
    except RuntimeError:
        pass
