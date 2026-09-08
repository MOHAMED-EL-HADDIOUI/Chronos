"""Profile _sync_stages: 60 sequential calls, cProfile + per-stage timing."""
import cProfile
import importlib.util
import io
import os
import pstats
import sys
import time
sys.path.insert(0, "packages")
sys.path.insert(0, "ml")
sys.path.insert(0, ".")
os.environ["LAKE_PATH"] = os.path.join(os.getenv("TEMP", "/tmp"), "proflk")
spec = importlib.util.spec_from_file_location("gwprof", "apps/api-gateway/app.py")
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)
# warm models
g._router()
d0 = {"event_id": "p0", "event_type": "transaction", "source": "t", "entity_id": "pe",
      "tenant_id": "t", "trace_id": "x", "timestamp": "2026-09-08T00:00:00Z", "payload": {"amount": 100}}
g._sync_stages(dict(d0), "pe", "t", {"amount": 100}, "transaction", True)
def run():
    for i in range(60):
        d = dict(d0, event_id=f"p{i}")
        g._sync_stages(d, "pe", "t", {"amount": 100}, "transaction", True)
t = time.time()
run()
print("60 calls wall:", round(time.time() - t, 2), "s")
pr = cProfile.Profile()
pr.enable()
run()
pr.disable()
ps = pstats.Stats(pr, stream=sys.stdout)
ps.sort_stats("cumulative")
ps.print_stats(18)
