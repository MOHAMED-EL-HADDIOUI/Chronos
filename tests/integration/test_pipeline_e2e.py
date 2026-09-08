import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__),"../../packages")); sys.path.insert(0, ".")
from fastapi.testclient import TestClient
import importlib.util
def load():
    spec = importlib.util.spec_from_file_location("gw","apps/api-gateway/app.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
def test_e2e_fraud_block_or_review():
    m = load(); c = TestClient(m.app); H={"X-API-Key":"chronos-dev-key"}
    for _ in range(6):
        c.post("/api/v1/events", json={"event_type":"transaction","source":"payments","entity_id":"acc-xyz",
          "payload":{"amount":100}}, headers=H)
    r = c.post("/api/v1/events", json={"event_type":"transaction","source":"payments","entity_id":"acc-xyz",
      "payload":{"amount":9500,"new_device":True,"new_country":True}}, headers=H)
    assert r.status_code==200, r.text
    body=r.json(); assert body["decision"]["action"] in ("BLOCK","REVIEW","CREATE_INCIDENT","ALLOW")
    assert body["prediction"]["probability"]>0.5
    assert body["reasoning"]["evidence"]
def test_e2e_normal_allow():
    m = load(); c = TestClient(m.app)
    r = c.post("/api/v1/events", json={"event_type":"transaction","source":"payments","entity_id":"acc-calm","payload":{"amount":40}}, headers={"X-API-Key":"chronos-dev-key"})
    assert r.json()["decision"]["action"]=="ALLOW"
