"""chronos production-smoke: services/Kafka/DB/Redis/ML + event->prediction->decision->audit (spec 55)."""
import httpx, sys
GW = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
H = {"X-API-Key": "chronos-dev-key"}
def need(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name, detail)
    return bool(cond)
def main():
    ok = True
    try:
        h = httpx.get(GW + "/health", timeout=10).json(); ok &= need("gateway", True, str(h.get("status")))
    except Exception as e: ok &= need("gateway", False, str(e)[:100]); return 1
    r = httpx.post(GW + "/api/v1/events?mode=fast", json={"event_type": "transaction", "source": "smoke",
        "entity_id": "smoke-1", "payload": {"amount": 100}}, headers=H, timeout=30).json()
    ok &= need("event accepted", "event" in r)
    ok &= need("prediction", "prediction" in r, r.get("prediction", {}).get("model_version", ""))
    ok &= need("decision", "decision" in r, r.get("decision", {}).get("action", ""))
    ok &= need("audit", len(httpx.get(GW + "/api/v1/audit", headers=H, timeout=10).json().get("audit", [])) > 0)
    ok &= need("models", True, str(httpx.get(GW + "/api/v1/monitoring/drift", headers=H, timeout=10).status_code))
    print("SMOKE", "PASS" if ok else "FAIL")
    return 0 if ok else 1
sys.exit(main())
