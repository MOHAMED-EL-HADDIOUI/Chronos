import importlib.util
from fastapi.testclient import TestClient
def load(p):
    s=importlib.util.spec_from_file_location("m",p); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
def test_lifecycle():
    gw=load("apps/api-gateway/app.py"); c=TestClient(gw.app); H={"X-API-Key":"chronos-dev-key"}
    r=c.post("/api/v1/events",json={"event_type":"transaction","source":"payments","entity_id":"acc-e2e","payload":{"amount":9000,"new_device":True}},headers=H).json()
    assert r["decision"]["action"] in ("BLOCK","REVIEW","CREATE_INCIDENT","ALLOW")
    assert c.get("/api/v1/metrics",headers=H).status_code==200
    assert c.get("/api/v1/audit",headers=H).status_code==200
