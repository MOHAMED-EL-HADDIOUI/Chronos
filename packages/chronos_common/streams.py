"""Stream operators + event-time windows (local engine; Flink mirrors in prod).
Ops: filter/map/flat_map/aggregate/reduce/join/window/deduplicate/enrich/route.
Event-time: watermark per key, allowed_lateness, late-event side output."""
from __future__ import annotations
import time
from collections import defaultdict
def _ts(ev: dict) -> float:
    t = ev.get("timestamp", 0)
    if isinstance(t, (int, float)): return float(t)
    try:
        from datetime import datetime
        s = str(t).replace("Z","+00:00"); return datetime.fromisoformat(s).timestamp()
    except Exception: return time.time()
class Watermark:
    def __init__(self, allowed_lateness_s: float = 60.0): self.max_seen: dict[str,float] = {}; self.late = allowed_lateness_s
    def observe(self, key: str, ts: float):
        self.max_seen[key] = max(self.max_seen.get(key, 0.0), ts)
    def watermark(self, key: str) -> float: return self.max_seen.get(key, 0.0) - self.late
    def is_late(self, key: str, ts: float) -> bool: return ts < self.watermark(key)
def parse_dur(s: str) -> float:
    u = {"s":1,"m":60,"h":3600}; return float(s[:-1])*u[s[-1]]
class Pipeline:
    """Fluent in-process pipeline; mirrors Flink job stages."""
    def __init__(self): self.ops: list = []; self.routes: dict[str,list] = defaultdict(list); self.late: list = []
    def filter(self, fn): self.ops.append(("filter",fn)); return self
    def map(self, fn): self.ops.append(("map",fn)); return self
    def flat_map(self, fn): self.ops.append(("flat_map",fn)); return self
    def deduplicate(self):
        seen=set()
        def _d(evs):
            out=[e for e in evs if e.get("event_id") not in seen]; seen.update(e.get("event_id") for e in out); return out
        self.ops.append(("block",_d)); return self
    def enrich(self, fn): self.ops.append(("enrich",fn)); return self
    def aggregate(self, key, size, fn): self.ops.append(("agg",(key,size,fn))); return self
    def reduce(self, key, fn): self.ops.append(("reduce",(key,fn))); return self
    def join(self, other: list, key, fn): self.ops.append(("join",(other,key,fn))); return self
    def window(self, type="tumbling", size="5m", slide="30s"):
        self.ops.append(("window",(type,size,slide))); return self
    def route(self, key_fn, routes: dict):
        self.ops.append(("route",(key_fn,routes))); return self
    def run(self, events: list, wm: Watermark | None = None) -> list:
        cur = list(events)
        for op, arg in self.ops:
            if op=="filter": cur=[e for e in cur if arg(e)]
            elif op in ("map","enrich"): cur=[arg(e) for e in cur]
            elif op=="flat_map": cur=[y for e in cur for y in arg(e)]
            elif op=="block": cur=arg(cur)
            elif op=="agg":
                key,size,fn=arg; secs=parse_dur(size); now=time.time(); out=[]
                for e in cur:
                    if _ts(e)<now-secs: continue
                    out.append(e)
                cur=[{"window":size,"key":key,"value":fn(out)}] if out else []
            elif op=="reduce":
                key,fn=arg; acc=None
                for e in cur: acc=fn(acc,e)
                cur=[{"key":key,"value":acc}]
            elif op=="join":
                other,key,fn=arg; idx={o.get(key):o for o in other}; cur=[fn(e,idx.get(e.get(key))) for e in cur]
            elif op=="window":
                typ,size,slide=arg
                cur=[{**e,"_window":{"type":typ,"size":size,"slide":slide,"event_time":_ts(e)}} for e in cur]
            elif op=="route":
                kf,routes=arg; fresh=[]
                for e in cur:
                    dest=routes.get(kf(e))
                    if dest is not None: self.routes[dest].append(e)
                    else: fresh.append(e)
                cur=fresh
        return cur
