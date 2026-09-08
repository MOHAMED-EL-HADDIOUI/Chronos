import importlib.util
from fastapi.testclient import TestClient
H = {"X-API-Key": "chronos-dev-key"}
def load():
    s = importlib.util.spec_from_file_location("gwt", "apps/api-gateway/app.py")
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
def test_tenant_isolation():
    m = load(); c = TestClient(m.app)
    c.post("/api/v1/events", json={"event_type": "transaction", "source": "t", "entity_id": "iso-A",
      "payload": {"amount": 10}}, headers={**H, "X-Tenant": "tenant-A"})
    c.post("/api/v1/events", json={"event_type": "transaction", "source": "t", "entity_id": "iso-B",
      "payload": {"amount": 10}}, headers={**H, "X-Tenant": "tenant-B"})
    a = c.get("/api/v1/events", headers={**H, "X-Tenant": "tenant-A"}).json()["events"]
    b = c.get("/api/v1/events", headers={**H, "X-Tenant": "tenant-B"}).json()["events"]
    assert all(e["tenant_id"] == "tenant-A" for e in a) and all(e["tenant_id"] == "tenant-B" for e in b)
    assert not {e["event_id"] for e in a} & {e["event_id"] for e in b}
def test_jwt_flow():
    m = load(); c = TestClient(m.app)
    t = c.post("/api/v1/auth/token", json={"api_key": "chronos-dev-key", "sub": "u", "role": "ANALYST", "tenant": "tenant-A"}).json()
    assert "access" in t
    r = c.get("/api/v1/events", headers={"Authorization": f"Bearer {t['access']}"})
    assert r.status_code == 200 and all(e["tenant_id"] == "tenant-A" for e in r.json()["events"])
def test_e2e_full_lifecycle_v2():
    m = load(); c = TestClient(m.app)
    for _ in range(6):
        c.post("/api/v1/events", json={"event_type": "transaction", "source": "payments", "entity_id": "lc-v2",
          "payload": {"amount": 100}}, headers=H)
    body = c.post("/api/v1/events", json={"event_type": "transaction", "source": "payments", "entity_id": "lc-v2",
      "payload": {"amount": 9500, "new_device": True, "new_country": True}}, headers=H).json()
    assert body["decision"]["action"] in ("BLOCK", "REVIEW", "CREATE_INCIDENT")
    d = body["decision"]
    assert all(k in d for k in ("policy_id", "policy_version", "model_id", "model_version", "features_version", "reasoning_version"))
    assert body["prediction"]["model_version"] and body["prediction"]["explanations"]
    assert body["reasoning"]["citations"] and body["prediction"]["probability"] > 0.5
    assert c.get("/metrics").status_code == 200 and c.get("/ready").status_code == 200
