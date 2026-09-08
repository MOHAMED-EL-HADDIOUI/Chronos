"""Temporal correlation v2: YAML sequences + counters + entity grouping."""
from __future__ import annotations
import os, time
import yaml
from collections import defaultdict, deque
def _load():
    with open(os.path.join(os.path.dirname(__file__),"../../config/sequences.yaml")) as f:
        return yaml.safe_load(f)["sequences"]
SEQS = _load()
def _dur(s): return {"s":1,"m":60,"h":3600}[s[-1]]*float(s[:-1])
OBS: dict[str, deque] = defaultdict(lambda: deque(maxlen=200))
def observe2(entity: str, signal: str, ts: float | None = None):
    OBS[entity].append((signal, ts or time.time()))
def evaluate(entity: str) -> list[dict]:
    hits = []
    for sq in SEQS:
        evts = sq.get("events",[]); win = _dur(sq.get("within","15m")); now=time.time()
        trail=[(s,t) for s,t in OBS[entity] if now-t<=win]
        if evts:
            j=0
            for s,_ in trail:
                if s==evts[j]: j+=1
                if j==len(evts): hits.append({"sequence":sq["name"],"severity":sq["severity"]}); break
        c = sq.get("counter")
        if c and sum(1 for s,_ in trail if s==c["signal"])>=c["threshold"]:
            hits.append({"sequence":sq["name"],"severity":sq["severity"]})
    return hits
