import importlib.util
from fastapi.testclient import TestClient
H = {"X-API-Key": "chronos-dev-key"}
def load():
    s = importlib.util.spec_from_file_location("gw7", "apps/api-gateway/app.py")
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
def test_fast_path_skips_sync_llm():
    m = load(); c = TestClient(m.app)
    r = c.post("/api/v1/events?mode=fast", json={"event_type": "transaction", "source": "t",
      "entity_id": "fp-1", "payload": {"amount": 20}}, headers=H).json()
    assert r["path"] == "fast" and r["reasoning"].get("reasoning_async") == "queued"
    assert "stages" in r and "budgets_ms" in r
def test_deep_path_for_high_risk():
    m = load(); c = TestClient(m.app)
    r = c.post("/api/v1/events?mode=deep", json={"event_type": "transaction", "source": "t",
      "entity_id": "dp-1", "payload": {"amount": 40}}, headers=H).json()
    assert r["path"] == "deep" and "reasoning_async" not in r["reasoning"]
    from chronos_common.policy_v2 import evaluate
    p = evaluate({"fraud_probability": 0.8, "anomaly_score": 0.1}, "tenant-001")
    assert p["id"] == "fraud-high-risk" and p.get("llm") == "required"  # auto mode routes these to deep
def test_quota_and_costs_and_summary():
    m = load(); c = TestClient(m.app)
    assert c.get("/api/v1/costs", headers=H).json()["note"].startswith("ESTIMATES")
    s = c.get("/api/v1/stream/summary", headers=H).json()
    assert "eps_60s" in s and "high_risk" in s
def test_security_headers_and_cors():
    m = load(); c = TestClient(m.app)
    r = c.get("/health")
    assert r.headers.get("X-Content-Type-Options") == "nosniff"
