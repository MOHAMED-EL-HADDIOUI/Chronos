"""Event correlation engine: sequences + temporal + entity graph (spec 25/26)."""
from __future__ import annotations
import time
from collections import defaultdict, deque
_seq: dict[str, deque] = defaultdict(lambda: deque(maxlen=50))
ATO_SEQ = ["failed_login","new_device","new_country","password_reset","large_transaction"]
def observe(entity: str, signal: str):
    _seq[entity].append((signal, time.time()))
def check_takeover(entity: str) -> bool:
    sigs = [s for s,_ in _seq[entity]]
    j = 0
    for s in sigs:
        if s == ATO_SEQ[j]: j += 1
        if j == len(ATO_SEQ): return True
    return False
GRAPH: dict[str, set[str]] = defaultdict(set)
def link(a: str, rel: str, b: str): GRAPH[f"{a}|{rel}"].add(b); GRAPH[f"{b}|{rel}"].add(a)
def neighbours(node: str, rel: str): return sorted(GRAPH.get(f"{node}|{rel}", set()))
