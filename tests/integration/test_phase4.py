import importlib.util
from fastapi.testclient import TestClient
def load():
    s=importlib.util.spec_from_file_location("gw2","apps/api-gateway/app.py"); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
H={"X-API-Key":"chronos-dev-key"}
def test_new_endpoints():
    m=load(); c=TestClient(m.app)
    c.post("/api/v1/events",json={"event_type":"transaction","source":"payments","entity_id":"g-1","payload":{"device_id":"d-9"}},headers=H)
    assert "neighbours" in c.get("/api/v1/graph/g-1",headers=H).json()
    assert "account_takeover" in c.get("/api/v1/correlate/g-1",headers=H).json()
    assert c.post("/api/v1/feedback",json={"decision_id":"x","verdict":"FP"},headers=H).json()["status"]=="recorded"
    assert "alert" in c.get("/api/v1/monitoring/drift",headers=H).json()
    assert c.post("/api/v1/replay",json={"topic":"chronos.events.raw"},headers=H).json()["replayed"]>=0
    assert "tenants" in c.get("/api/v1/admin/tenants",headers=H).json()
    ev=c.post("/api/v1/events",json={"event_type":"login","source":"auth","entity_id":"g-2","payload":{}},headers=H).json()
    assert ev["reasoning"]["citations"]
