"""Serialization: JSON vs compact JSON vs pickle (size/latency) (spec 58)."""
import json, pickle, time
ev = {"event_id": "x"*36, "event_type": "transaction", "payload": {"amount": 9500, "m": "m-1"}, "features": {f"f{i}": i*1.5 for i in range(10)}}
for name, enc, dec in [("json", lambda: json.dumps(ev), lambda s: json.loads(s)),
    ("json-compact", lambda: json.dumps(ev, separators=(",", ":")), lambda s: json.loads(s)),
    ("pickle", lambda: pickle.dumps(ev), lambda s: pickle.loads(s))]:
    s = enc(); t = time.time()
    for _ in range(5000): dec(enc())
    print(name, "bytes:", len(s) if isinstance(s, (bytes, str)) else 0, "per-op us:", round((time.time()-t)/5000*1e6,1))
print("decision: JSON-compact default (ecosystem + evolution); pickle rejected (security); protobuf/avro deferred (complexity not justified at this size).")
