"""Tenant fairness + quota tests (spec 36/37): noisy tenant must not starve others; 429 enforced."""
import importlib.util
from fastapi.testclient import TestClient
H = {"X-API-Key": "chronos-dev-key"}
def load():
    s = importlib.util.spec_from_file_location("gwf", "apps/api-gateway/app.py")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m
def test_noisy_tenant_isolated():
    m = load()
    c = TestClient(m.app)
    for i in range(30):
        c.post("/api/v1/events", json={"event_type": "telemetry", "source": "t",
               "entity_id": f"n-{i % 5}", "payload": {}}, headers={**H, "X-Tenant": "tenant-noisy"})
    r = c.post("/api/v1/events", json={"event_type": "transaction", "source": "t",
               "entity_id": "quiet-1", "payload": {"amount": 50}}, headers={**H, "X-Tenant": "tenant-quiet"})
    assert r.status_code == 200 and r.json()["decision"]["action"] == "ALLOW"
    q = c.get("/api/v1/events", headers={**H, "X-Tenant": "tenant-quiet"}).json()["events"]
    assert all(e["tenant_id"] == "tenant-quiet" for e in q)
def test_quota_429_enforced():
    import asyncio
    from chronos_common import ratelimit
    async def hammer():
        denied = 0
        for _ in range(25):
            if not await ratelimit.allow("ut:quota", 10, 60):
                denied += 1
        return denied
    assert asyncio.run(hammer()) == 15
