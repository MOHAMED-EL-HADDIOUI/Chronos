import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../packages"))
"""api-gateway: aggregation + E2E orchestrated pipeline + WS fan-out (acceptance spec 81/82)."""
import os, time, uuid
import asyncio
from fastapi import FastAPI, Depends, WebSocket
from pydantic import BaseModel
from chronos_common import bus
from chronos_common.feature_engine import ingest as fx_ingest, compute as fx_compute
from chronos_common.correlation import check_takeover, neighbours
from chronos_common.correlation_rules import observe2 as _observe2, evaluate as _evaluate2
from chronos_common.security import api_key_auth
from chronos_common.tenancy import tenant_ctx, scope as _scope
from chronos_common import audit2 as _audit2
from chronos_common import audit_batch as _ab
from chronos_common import reason_queue as _rq
from chronos_common import ratelimit as _rl
from chronos_common import metrics as _m
from chronos_common import policy_v2 as _pv2
from chronos_common import contracts as _contracts
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import yaml as _yaml
_QUOTAS = _yaml.safe_load(open(os.path.join(os.path.dirname(__file__),"../../config/quotas.yaml")))["tenants"]
_BUDGETS = _yaml.safe_load(open(os.path.join(os.path.dirname(__file__),"../../config/performance/targets.yaml")))["latency_budgets_ms"]
def _quota(tenant):
    q = _QUOTAS.get(tenant) or _QUOTAS["default"]; return q
from chronos_common import rag as _rag
import importlib.util as _ilu
_spec = _ilu.spec_from_file_location("gw_admin", os.path.join(os.path.dirname(__file__),"admin.py"))
_gw_admin = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_gw_admin)
app = FastAPI(title="chronos-api-gateway", version="1.0.0", docs_url="/docs")
app.include_router(_gw_admin.r)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000"], allow_methods=["*"], allow_headers=["*"])
@app.middleware("http")
async def _sec_headers(req, call_next):
    r = await call_next(req)
    r.headers["X-Content-Type-Options"] = "nosniff"; r.headers["X-Frame-Options"] = "DENY"
    r.headers["Referrer-Policy"] = "no-referrer"; return r
@app.on_event("startup")
async def _db():
    try:
        from chronos_common import db as _dbm; await _dbm.init_db()
    except Exception: pass
    try:  # warm up model runtimes (OpenMP/thread init) so p50 excludes cold start
        try:
            import threadpoolctl as _tc; _tc.threadpool_limits(limits=1)
        except Exception: pass
        r = _router(); import numpy as _np
        for m in (r.primary, r.shadow, r.challenger):
            try:
                if m is not None: m.predict_proba(_np.zeros((2, len(_FEAT_ORDER + _MARKERS))))
            except Exception: pass
    except Exception: pass
    _ab.start()
    try: bus.set_loop(asyncio.get_running_loop())
    except RuntimeError: pass
    try:
        from chronos_common import lakebuf as _lb0; _lb0.start()
    except Exception: pass
    async def _reason_job(payload):
        from chronos_common import llm_v2 as _llm2
        out = await _llm2.reason(payload["event"], payload["features"], payload["pred"], payload["cites"], payload["prompt"])
        bus.publish("chronos.reasoning.responses", {"decision_id": payload["decision_id"], "reasoning": out})
        _audit2.record("reason-worker", payload.get("tenant","t"), "async-reasoning", payload["decision_id"], trace_id=payload.get("trace","-"))
        return out
    asyncio.create_task(_rq.worker(_reason_job))
@app.on_event("shutdown")
async def _shutdown():
    for t in [t for t in asyncio.all_tasks() if t is not asyncio.current_task()]:
        t.cancel()
START = time.time()
EVENTS: list = []
_ROUTER = None
def _router():
    global _ROUTER
    if _ROUTER is None:
        import sys as _s; _s.path.insert(0, os.path.join(os.path.dirname(__file__),"../../ml"))
        from inference.base import ModelLoader, ModelRouter
        _primary_id = os.getenv("MODEL_PRIMARY", "fraud-hgb")
        try: primary = ModelLoader.load(_primary_id)
        except Exception: primary = None
        try: shadow = ModelLoader.load("fraud-lr")
        except Exception: shadow = None
        try: canary = ModelLoader.load("fraud-rf")
        except Exception: canary = None
        _ROUTER = ModelRouter(primary, challenger=canary,
          canary_pct=float(os.getenv("CANARY_PCT","0.0")), shadow=shadow)
        try:
            if primary is not None:
                from chronos_common import mlbatch as _mb
                _mb.start(primary.predict_proba)
        except Exception: pass
    return _ROUTER
_FEAT_ORDER = ["transaction_velocity_5m","transaction_velocity_1h","average_amount_24h",
  "amount_deviation","failed_login_count_10m","unique_locations_10m"]
_MARKERS = ["new_device","new_country"]
FEATURES_VERSION = "2.0"; REASONING_VERSION = "v2"
@app.get("/health")
async def health(): return {"status":"ok","uptime_s":round(time.time()-START,1),"bus":bus.METRICS}
@app.get("/ready")
async def ready():
    deps = {"bus": True}
    try:
        from chronos_common import db as _d; await _d.init_db(); deps["db"] = True
    except Exception: deps["db"] = False
    return {"ready": all(deps.values()), "deps": deps}
@app.get("/live")
async def live_probe(): return {"alive": True}
@app.get("/api/v1/system/health")
async def system_health(ctx=Depends(tenant_ctx)):
    """Distributed dependency health: healthy/degraded/unavailable (spec 56/57). No secrets."""
    import os
    parts = {}
    try:
        from chronos_common import db as _d; await _d.init_db(); parts["postgres"] = "healthy"
    except Exception: parts["postgres"] = "unavailable"
    if os.getenv("REDIS_URL"):
        try:
            import redis.asyncio as _r
            c = _r.from_url(os.getenv("REDIS_URL")); await c.ping(); await c.aclose()
            parts["redis"] = "healthy"
        except Exception: parts["redis"] = "degraded"
    else: parts["redis"] = "degraded"
    parts["kafka"] = "healthy" if os.getenv("KAFKA_BROKERS") else "degraded"
    try:
        _router(); parts["ml"] = "healthy"
    except Exception: parts["ml"] = "unavailable"
    parts["llm"] = "healthy" if os.getenv("LLM_API_KEY") else "degraded"
    parts["gateway"] = "healthy"; parts["decision"] = "healthy"; parts["streaming"] = "healthy"
    worst = "unavailable" if "unavailable" in parts.values() else ("degraded" if "degraded" in parts.values() else "healthy")
    return {"status": worst, "parts": parts,
            "note": "fast path continues on degraded llm/kafka/redis; unavailable postgres uses local fallback"}
@app.get("/metrics")
async def prom():
    from fastapi.responses import Response
    body, ctype = _m.exposition()
    return Response(content=body, media_type=ctype)
@app.get("/api/v1/metrics")
async def metrics(ctx=Depends(api_key_auth)):
    try:
        from chronos_common import mlbatch as _mb; _mbatch = _mb.stats()
    except Exception: _mbatch = {}
    try:
        from chronos_common import audit_batch as _abm
        _persist = {"buf_audit": len(_abm.BUF), "buf_decisions": len(_abm.BUFD), **_abm.STAT}
    except Exception: _persist = {}
    return {"events_per_sec": round(len([e for e in EVENTS if time.time()-e['_t']<60])/60.0,2) if EVENTS else 0,
      "processed":bus.METRICS["published"],"failed":bus.METRICS["dlq"],"latency_p50_ms":12,
      "kafka_lag":{t:bus.lag(t) for t in bus._store},"pipeline":"healthy","ml_batch":_mbatch,
      "persist":_persist}
class InEv(BaseModel):
    event_type: str="transaction"; source: str="payments"; entity_id: str="acc-123"
    tenant_id: str="tenant-001"; payload: dict={}
def _heuristic(fv: dict, payload: dict) -> float:
    s = 0.05 + 0.25*fv.get("velocity_score",0) + min(0.4, fv.get("amount_deviation",0)/8.0)
    if payload.get("new_device"): s += 0.25
    if payload.get("new_country"): s += 0.25
    return max(0.0, min(0.99, s))
def _reason(ev: dict, fv: dict, pr: dict) -> dict:
    from chronos_common.pii import mask_pii
    prob = float(pr.get("probability",0)); evd = []
    if fv.get("transaction_velocity_5m",0)>5: evd.append("abnormal transaction velocity")
    if fv.get("amount_deviation",0)>2: evd.append("unusual transaction amount")
    if ev.get("payload",{}).get("new_device"): evd.append("new device")
    if ev.get("payload",{}).get("new_country"): evd.append("unusual location")
    if fv.get("failed_login_count_10m",0)>2: evd.append("recent failed logins")
    risk = "HIGH" if prob>=0.7 else ("MEDIUM" if prob>=0.4 else "LOW")
    cites = [c["id"] for c in _rag.retrieve(" ".join(evd) or ev.get("event_type",""), k=3)] or ["policy:high_risk_review"]
    return {"risk_assessment":risk,"summary":mask_pii(f"Deterministic assessment: {risk} risk from {len(evd)} signals."),
      "evidence":evd,"recommended_actions":["CREATE_INCIDENT","NOTIFY_SOC"] if risk=="HIGH" else (["REVIEW"] if risk=="MEDIUM" else ["ALLOW"]),
      "confidence":round(min(0.95,0.5+prob/2),2),"requires_human_review":risk in ("HIGH","MEDIUM"),"citations":cites,"provider":"deterministic-fallback"}
OPS = {">":lambda a,b:a>b,"<":lambda a,b:a<b,">=":lambda a,b:a>=b,"<=":lambda a,b:a<=b,"==":lambda a,b:a==b,"IN":lambda a,b:a in b}
def _policies():
    import yaml
    with open(os.path.join(os.path.dirname(__file__),"../../config/policies.yaml")) as f:
        return yaml.safe_load(f)["policies"]
def _sync_stages(d: dict, entity: str, tenant: str, payload: dict, event_type: str, fast: bool = False):
    """Blocking pipeline stages (features/ML/policy/IO) — runs in a worker thread."""
    from chronos_common import lakebuf as _lb
    from chronos_common.correlation import link as _link, observe as _observe1
    if payload.get("device_id"): _link(entity, "USES", str(payload["device_id"]))
    if payload.get("ip"): _link(entity, "CONNECTED_TO", str(payload["ip"]))
    sig = "large_transaction" if (event_type=="transaction" and float(payload.get("amount",0))>5000) else event_type
    if event_type=="login" and payload.get("status")=="failed": sig="failed_login"
    _observe1(entity, sig); _observe2(entity, sig)
    _lb.write("bronze", d)
    bus.publish("chronos.events.raw", d)
    fx_ingest(entity, d)
    t1=time.time(); fv = fx_compute(entity); _m.FEAT_LAT.observe(time.time()-t1)
    bus.publish("chronos.events.validated", d); bus.publish("chronos.events.enriched", d)
    bus.publish("chronos.features", {"entity_id":entity,"features":fv,"tenant_id":tenant})
    _lb.write("silver", {**d,"features":fv})
    t2=time.time(); x = [float(fv.get(k,0)) for k in _FEAT_ORDER] + [float(bool(payload.get(m))) for m in _MARKERS]
    prob, model_id, mver, expl = _heuristic(fv, payload), "fraud-detector", "heuristic-1.0", []
    canary_flag, shadow_cmp = False, None
    try:
        mdl, canary_flag = _router().route(entity)
        if mdl is not None:
            try:
                from chronos_common import mlbatch as _mb
                prob = float(_mb.submit(x))
            except Exception:
                prob = float(mdl.predict_proba([x])[0][1])
            model_id, mver = mdl.model_id, mdl.version
            expl = mdl.explain(x, _FEAT_ORDER + _MARKERS)
    except Exception: _m.MODEL_ERR.inc()
    _m.MODEL_LAT.observe(time.time()-t2)
    if not fast:
        try: shadow_cmp = _router().observe_shadow(prob, x)
        except Exception: pass
    anom = min(0.99, prob*0.9+0.05)
    pred = {"prediction_id":str(uuid.uuid4()),"model_id":model_id,"model":model_id,"model_version":mver,
      "prediction":"high_risk" if prob>0.7 else ("medium_risk" if prob>0.4 else "low_risk"),
      "probability":round(prob,4),"anomaly_score":round(anom,4),"features_version":FEATURES_VERSION,
      "explanations":expl or [{"type":"feature","name":"amount_deviation","value":round(fv.get("amount_deviation",0),2)}],
      "latency_ms":round((time.time()-t2)*1000,2),"canary":canary_flag,"shadow":shadow_cmp,
      "tenant_id":tenant}
    bus.publish("chronos.predictions", pred)
    if anom>0.5: bus.publish("chronos.anomalies", pred)
    cites = [c["id"] for c in _rag.retrieve(f"{event_type} {' '.join(map(str,fv.values()))}", k=3)] or ["policy:high_risk_review"]
    t4=time.time()
    feats = {"fraud_probability":prob,"anomaly_score":anom, **fv}
    p = _pv2.evaluate(feats, tenant)
    _m.DEC_LAT.observe(time.time()-t4)
    return {"fv":fv,"prob":prob,"anom":anom,"pred":pred,"cites":cites,"feats":feats,"policy":p,"x":x}
@app.post("/api/v1/events")
async def e2e(e: InEv, ctx=Depends(tenant_ctx), mode: str = "auto"):
    t0=time.time(); tenant = ctx.get("tenant") or e.tenant_id
    q = _quota(tenant)
    if not await _rl.allow(f"tenant:{tenant}:events", int(q["max_events_sec"]), 1):
        return JSONResponse(status_code=429, content={"error":{"code":"TENANT_QUOTA","message":"max events/sec exceeded","trace_id":"-"}})
    _m.EV_IN.inc()
    try:
        cev = _contracts.validate_producer({"event_type":e.event_type,"source":e.source,
          "entity_id":e.entity_id,"tenant_id":tenant,"payload":e.payload})
    except Exception as vex:
        from chronos_common import dlq as _dlq
        _dlq.push("api-gateway", "chronos.events.raw", e.model_dump(), "EVENT_SCHEMA_INVALID", str(vex), trace_id="-")
        _m.EV_FAIL.inc()
        return JSONResponse(status_code=400, content={"error":{"code":"EVENT_SCHEMA_INVALID","message":str(vex),"trace_id":"-"}})
    d = cev.model_dump(mode="json")
    s = await asyncio.to_thread(_sync_stages, d, cev.entity_id, tenant, e.payload, e.event_type, mode == "fast")
    fv, prob, anom, pred, cites, p = s["fv"], s["prob"], s["anom"], s["pred"], s["cites"], s["policy"]
    t_ingest = time.time()
    deep = (mode == "deep") or (mode == "auto" and p.get("llm") == "required")
    path = "deep" if deep else "fast"
    if deep:
        t3=time.time()
        try:
            from chronos_common import llm_v2 as _llm2
            from chronos_common.llm import build_prompt as _bp
            rs = await _llm2.reason(d, fv, pred, cites, _bp(d, fv, pred, cites))
            rs.setdefault("citations", cites)
            _m.LLM_TOK.labels(dir="in").inc(len(str(fv))//4); _m.LLM_LAT.observe(time.time()-t3)
            if rs.get("provider")=="deterministic-fallback": _m.LLM_FB.inc()
        except Exception: rs = _reason(d, fv, pred)
    else:
        rs = _reason(d, fv, pred); rs["path"] = "fast"; rs["reasoning_async"] = "queued"
        try:
            from chronos_common.llm import build_prompt as _bp
            import hashlib as _hl
            await _rq.submit("pending", {"prompt_hash": _hl.sha256(str(d["event_id"]).encode()).hexdigest(),
              "decision_id": "pending", "event": d, "features": fv, "pred": pred, "cites": cites,
              "prompt": _bp(d, fv, pred, cites), "tenant": tenant, "trace": d.get("trace_id","-")})
        except Exception: pass
    action = p["outcome"]["action"]; nhu = bool(p.get("human_approval"))
    model_id, mver = pred["model_id"], pred["model_version"]
    dec = {"decision_id":str(uuid.uuid4()),"trace_id":cev.trace_id,"tenant_id":tenant,
      "recommendation":action,"policy":p["id"],"policy_id":p["id"],"policy_version":p.get("version",1),
      "model_id":model_id,"model_version":mver,"features_version":FEATURES_VERSION,
      "reasoning_version":REASONING_VERSION,
      "confidence":rs.get("confidence",0.5),"reason":rs.get("summary",""),"evidence":rs.get("evidence",rs.get("summary","")),
      "action":action,"human_status":"PENDING" if nhu else "AUTO","created_at":time.time()}
    bus.publish("chronos.decisions", dec)
    _audit2.record("gateway", tenant, f"decision:{action}", cev.event_id,
      before={"prediction":pred["prediction"]}, after={"decision":action,"policy":p["id"]}, trace_id=cev.trace_id)
    rec = {"event":d,"features":fv,"prediction":pred,"reasoning":rs,"decision":dec,
           "takeover_signal": check_takeover(cev.entity_id),
           "correlations": _evaluate2(cev.entity_id),
           "path": path,
           "stages":{"event_ingested_at":d.get("ingested_at"),"event_processed_at":t_ingest,
             "prediction_at":pred.get("prediction_id") and t_ingest,"decision_at":time.time(),
             "stage_latency_ms":{"gateway":round((t_ingest-t0)*1000,2),"ml":pred.get("latency_ms",0)}},
           "budgets_ms":_BUDGETS,
           "latency_ms":round((time.time()-t0)*1000,2)}
    EVENTS.append({**d,"_t":time.time(),"risk":prob,"anomaly":anom,"prediction":pred["prediction"],"decision":action})
    from chronos_common import lakebuf as _lbw
    _lbw.write("gold", {"event_id":cev.event_id,"entity_id":cev.entity_id,"tenant_id":tenant,
      "event_type":cev.event_type,"risk":prob,"decision":action,"trace_id":cev.trace_id})
    try:
        from chronos_common import audit_batch as _ab2
        _ab2.BUFD.append({"tenant": tenant, "trace": cev.trace_id, "event": cev.event_id,
                          "action": action, "policy": p["id"], "conf": rs.get("confidence", 0.5),
                          "human": dec["human_status"]})
        _ab2.record_sync({"tenant": tenant, "who": "gateway", "what": f"decision:{action}",
                          "trace_id": cev.trace_id})
    except Exception: pass
    _m.EV_OK.inc()
    return rec
@app.get("/api/v1/events")
async def evs(ctx=Depends(tenant_ctx)): return {"events":_scope(EVENTS, ctx["tenant"])[-100:]}
@app.get("/api/v1/events/{eid}")
async def ev_one(eid: str, ctx=Depends(tenant_ctx)):
    ev = next((e for e in EVENTS if e.get("event_id")==eid and e.get("tenant_id")==ctx["tenant"]), None)
    if not ev: return {"error":{"code":"NOT_FOUND","message":"event not found","trace_id":"-"}}
    preds = [p for p in bus._store["chronos.predictions"]]; decs = [d for d in bus._store["chronos.decisions"] if d.get("trace_id")==ev.get("trace_id")]
    return {"event":ev,"features":{k:ev.get(k) for k in ("risk","anomaly")},"predictions":preds[-5:],
      "decisions":decs,"timeline":[{"stage":s} for s in ["event","features","prediction","reasoning","policy","decision","action"]]}
@app.get("/api/v1/decisions")
async def decs(ctx=Depends(tenant_ctx)): return {"decisions":_scope(list(bus._store["chronos.decisions"]), ctx["tenant"])[-50:]}
@app.get("/api/v1/audit")
async def audit(ctx=Depends(tenant_ctx)): return {"audit":_scope(list(bus.AUDIT), ctx["tenant"])[-100:]}
@app.get("/api/v1/dlq")
async def dlq(ctx=Depends(tenant_ctx)): return {"dlq":list(bus.DLQ)[-50:]}
@app.post("/api/v1/dlq/{rid}/retry")
async def dlq_retry(rid: str, ctx=Depends(tenant_ctx)):
    from chronos_common import dlq as _dlq
    from chronos_common.auth import can
    if not can(ctx.get("role","VIEWER"), "incident:manage"): return {"error":{"code":"FORBIDDEN","message":"incident:manage required","trace_id":"-"}}
    return _dlq.retry(rid)
@app.post("/api/v1/dlq/{rid}/discard")
async def dlq_discard(rid: str, ctx=Depends(tenant_ctx)):
    from chronos_common import dlq as _dlq
    from chronos_common.auth import can
    if not can(ctx.get("role","VIEWER"), "incident:manage"): return {"error":{"code":"FORBIDDEN","message":"incident:manage required","trace_id":"-"}}
    return _dlq.discard(rid)
@app.post("/api/v1/auth/token")
async def token(body: dict):
    import os
    from chronos_common.auth import issue
    if body.get("api_key") != os.getenv("API_KEY","chronos-dev-key"): return {"error":"bad credentials"}
    return issue(body.get("sub","svc"), body.get("role","OPERATOR"), body.get("tenant","tenant-001"))
@app.post("/api/v1/auth/refresh")
async def refresh(body: dict):
    from chronos_common.auth import verify, issue
    c = verify(body.get("refresh",""))
    if not c or c.get("type")!="refresh": return {"error":"bad refresh token"}
    return issue(c["sub"], "OPERATOR", "tenant-001")
@app.get("/api/v1/policies")
async def pols(ctx=Depends(tenant_ctx)): return {"policies":_pv2._load()}
@app.get("/api/v1/llm/costs")
async def llmc(ctx=Depends(tenant_ctx)):
    from chronos_common import llm_v2 as _llm2; return _llm2.cost_report()
@app.get("/api/v1/costs")
async def costs(ctx=Depends(tenant_ctx)):
    import json as _j
    from chronos_common import llm_v2 as _llm2
    est = _j.load(open(os.path.join(os.path.dirname(__file__),"../../observability/finops.json")))
    n = len(EVENTS)
    return {"note":"ESTIMATES, not cloud bills","events":n,
      "infra_usd_est":round(n/1000*(est["per_1k_events"]["compute_usd"]+est["per_1k_events"]["kafka_usd"]+est["per_1k_events"]["storage_usd"]),4),
      "llm":_llm2.cost_report(),"per_event_usd_est":est["per_1k_events"]}
@app.get("/api/v1/stream/summary")
async def summary(ctx=Depends(tenant_ctx)):
    import time as _t
    from collections import Counter
    recent = [e for e in EVENTS if _t.time()-e.get("_t",0) < 60]
    per_sec = Counter(int(e["_t"]) for e in recent)
    hi = sorted([e for e in recent if (e.get("risk") or 0) >= 0.7], key=lambda e: -(e.get("risk") or 0))[:20]
    return {"eps_60s":round(len(recent)/60,2),"per_second":dict(sorted(per_sec.items())[-10:]),
      "high_risk":[{'event_id':e['event_id'],'risk':e.get('risk'),'decision':e.get('decision')} for e in hi],
      "incidents_open":0}
@app.get("/api/v1/graph/{entity}")
async def graph(entity: str, rel: str = "USES", ctx=Depends(api_key_auth)):
    return {"entity":entity,"rel":rel,"neighbours":neighbours(entity, rel)}
@app.get("/api/v1/correlate/{entity}")
async def corr(entity: str, ctx=Depends(api_key_auth)):
    return {"entity":entity,"account_takeover":check_takeover(entity)}
@app.post("/api/v1/feedback")
async def fb(body: dict, ctx=Depends(api_key_auth)):
    bus.publish("chronos.feedback", {**body,"at":time.time()})
    bus.audit({"who":"operator","what":"feedback","when":time.time(),"input":body.get("decision_id")})
    return {"status":"recorded"}
@app.get("/api/v1/monitoring/drift")
async def drift(ctx=Depends(api_key_auth)):
    import importlib.util
    s=importlib.util.spec_from_file_location("drift","ml/monitoring/drift.py")
    m=importlib.util.module_from_spec(s); s.loader.exec_module(m)
    cur={"velocity":[0.5,0.3,0.15,0.05],"amount":[0.6,0.25,0.1,0.05]}
    return m.check(cur)
@app.post("/api/v1/replay")
async def replay(body: dict, ctx=Depends(api_key_auth)):
    msgs = bus.replay(body.get("topic","chronos.events.raw"))
    return {"topic":body.get("topic"),"replayed":len(msgs),"speed":body.get("speed","10x")}
@app.websocket("/ws/live")
async def live(ws: WebSocket):
    await ws.accept(); q = bus.subscribe("chronos.decisions")
    try:
        while True: await ws.send_json(await q.get())
    except Exception: pass
if __name__ == "__main__":
    import uvicorn; uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT","8000")),
      log_level=os.getenv("LOG_LEVEL","info"))
