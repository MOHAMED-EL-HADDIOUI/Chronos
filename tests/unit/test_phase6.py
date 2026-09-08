import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../packages"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../ml"))
os.environ["API_KEY"] = "chronos-dev-key"

def test_contracts_v2():
    from chronos_common.contracts import validate_producer, validate_consumer, fingerprint
    e = validate_producer({"event_type": "transaction", "source": "t", "entity_id": "e"})
    assert e.partition_key == "e" and e.correlation_id == e.trace_id and e.event_version == 1
    assert validate_consumer(e.model_dump(mode="json")).event_id == e.event_id
    assert len(fingerprint({"a": 1})) == 16

def test_history_bounded():
    from chronos_common.feature_engine import ingest, _hist
    for i in range(2000):
        ingest("mem-e", {"event_type": "telemetry", "payload": {}, "entity_id": "mem-e"})
    assert len(_hist["mem-e"]) <= 1000
def test_stream_operators():
    from chronos_common.streams import Pipeline, Watermark
    evs = [{"event_id": str(i), "v": i, "k": "a"} for i in range(6)]
    out = (Pipeline().filter(lambda e: e["v"] > 1).map(lambda e: {**e, "w": e["v"] * 2})
           .deduplicate().window(type="sliding", size="5m", slide="30s").run(evs))
    assert len(out) == 4 and all("_window" in e for e in out)
    wm = Watermark(allowed_lateness_s=60); wm.observe("a", 1000.0)
    assert wm.is_late("a", 900.0) and not wm.is_late("a", 999.0)

def test_correlation_v2():
    from chronos_common.correlation_rules import observe2, evaluate
    for s in ["failed_login", "new_device", "geo_change", "password_reset", "transaction"]:
        observe2("ato-e", s)
    assert any(h["sequence"] == "account_takeover" for h in evaluate("ato-e"))

def test_feature_registry():
    from chronos_common.feature_registry import register, versions, get
    register("ut_feat", version="v9", description="u")
    assert any(d["version"] == "v9" for d in versions("ut_feat"))
    assert get("ut_feat")["version"]

def test_policy_v2():
    from chronos_common.policy_v2 import evaluate
    p = evaluate({"fraud_probability": 0.95, "anomaly_score": 0.1}, "tenant-001")
    assert p["outcome"]["action"] == "BLOCK" and p["id"] == "fraud-critical-block"
    p2 = evaluate({"fraud_probability": 0.1, "anomaly_score": 0.1}, "tenant-001")
    assert p2["outcome"]["action"] == "ALLOW"

def test_auth_jwt():
    from chronos_common.auth import issue, verify, can
    t = issue("u", "ANALYST", "tenant-A")
    c = verify(t["access"])
    assert c["tenant"] == "tenant-A" and can("ANALYST", "incident:manage") and not can("VIEWER", "incident:manage")

def test_router_shadow_canary():
    from inference.base import ModelRouter, ModelLoader
    r = ModelRouter(ModelLoader.load("fraud-hgb"), challenger=None, canary_pct=0.0, shadow=ModelLoader.load("fraud-lr"))
    m, is_can = r.route("any"); assert m is not None and is_can is False
    assert r.observe_shadow(0.9, [1, 2, 3, 0.5, 0, 1, 0, 0]) is not None

def test_drift_ks():
    from inference.base import ModelMonitor
    assert ModelMonitor.ks([1, 2, 3], [1, 2, 3]) == 0.0
    assert ModelMonitor.ks([1, 1, 1], [9, 9, 9]) > 0.5
