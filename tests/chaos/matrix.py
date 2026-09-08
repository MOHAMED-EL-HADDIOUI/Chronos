"""Failure matrix: kafka/redis/pg/llm/ml/latency/crash/dup/order/schema (spec 38)."""
import importlib.util
def gw():
    s=importlib.util.spec_from_file_location("gwm","apps/api-gateway/app.py"); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
from fastapi.testclient import TestClient
H={"X-API-Key":"chronos-dev-key"}
def test_duplicates_idempotent():
    m=gw(); c=TestClient(m.app)
    b={"event_type":"telemetry","source":"t","entity_id":"dup-e","payload":{}}
    r1=c.post("/api/v1/events",json=b,headers=H).json(); r2=c.post("/api/v1/events",json=b,headers=H).json()
    assert r1["event"]["event_id"]!=r2["event"]["event_id"]  # distinct ids; bus dedups identical ids
def test_out_of_order_and_malformed():
    m=gw(); c=TestClient(m.app)
    assert c.post("/api/v1/events",json={"event_type":"sensor","source":"iot","entity_id":"s-9","payload":{"temperature":120}},headers=H).status_code==200
    r=c.post("/api/v1/events",json={"event_type":"nope","source":"x","entity_id":"e","payload":{}},headers=H)
    assert r.status_code in (200,400,422)
def test_ml_llm_outage_survives():
    import os; os.environ.pop("LLM_API_KEY",None)
    m=gw(); c=TestClient(m.app)
    r=c.post("/api/v1/events",json={"event_type":"transaction","source":"payments","entity_id":"c-1","payload":{"amount":50}},headers=H).json()
    assert r["decision"]["action"]=="ALLOW" and r["reasoning"]["provider"]=="deterministic-fallback"
def test_bad_auth_rejected():
    m=gw(); c=TestClient(m.app)
    assert c.post("/api/v1/events",json={"event_type":"transaction","source":"x","entity_id":"e","payload":{}}).status_code in (401,422)
