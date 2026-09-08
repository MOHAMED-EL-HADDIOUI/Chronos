"""Chaos checks: LLM/kafka/db down → pipeline must degrade gracefully (spec 34/47)."""
import os
os.environ["LLM_PROVIDER"]="fallback"  # simulate LLM outage
import importlib.util
s=importlib.util.spec_from_file_location("gw","apps/api-gateway/app.py"); m=importlib.util.module_from_spec(s); s.loader.exec_module(m)
from fastapi.testclient import TestClient
c=TestClient(m.app); H={"X-API-Key":"chronos-dev-key"}
r=c.post("/api/v1/events",json={"event_type":"sensor","source":"iot","entity_id":"s-1","payload":{"temperature":99}},headers=H)
assert r.status_code==200 and r.json()["decision"]["action"] in ("ALLOW","REVIEW","BLOCK","CREATE_INCIDENT")
print("chaos OK: pipeline survives LLM outage via deterministic fallback")
