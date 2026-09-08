"""LLM v2: evidence-first pipeline, secondary provider, cost ledger (spec 18-21).
LLM never authoritative over scores/policies/auth. Fallback: primary -> secondary -> deterministic -> rules."""
from __future__ import annotations
import hashlib, json, os, time
LEDGER: dict = {"calls":0,"fallbacks":0,"tokens_in":0,"tokens_out":0,"latency_ms":[],"cache_hits":0}
CACHE: dict[str,dict] = {}
def _hash(prompt: str) -> str: return hashlib.sha256(prompt.encode()).hexdigest()[:16]
def evidence_first(event, features, prediction, citations) -> dict:
    prob = float(prediction.get("probability",0))
    facts = [{"type":"feature","name":k,"value":v} for k,v in list(features.items())[:6]]
    facts.append({"type":"model","name":prediction.get("model","?"),"version":prediction.get("model_version","?"),"score":prob})
    unc = "low-signal" if prob<0.4 else ("borderline" if prob<0.7 else "high-signal")
    risk = "HIGH" if prob>=0.7 else ("MEDIUM" if prob>=0.4 else "LOW")
    return {"assessment":risk+"_RISK","summary":f"Deterministic evidence-first assessment: {risk} ({len(facts)} facts).",
      "evidence":{"FACT":facts,"INFERENCE":[f"risk band {risk} from score {prob}"],
        "RECOMMENDATION":["CREATE_INCIDENT" if risk=="HIGH" else ("REVIEW" if risk=="MEDIUM" else "ALLOW")],
        "UNCERTAINTY":[unc]},
      "recommendation":"REVIEW" if risk in ("HIGH","MEDIUM") else "ALLOW",
      "confidence":round(min(0.95,0.5+prob/2),2),"citations":citations,"provider":"deterministic-fallback"}
async def reason(event, features, prediction, citations, prompt: str):
    from .llm import generate
    key = _hash(prompt)
    if key in CACHE: LEDGER["cache_hits"]+=1; return {**CACHE[key],"cached":True}
    LEDGER["calls"]+=1; t0=time.time()
    LEDGER["tokens_in"]+=len(prompt)//4
    out = await generate(event, features, prediction, citations)
    if out is None and os.getenv("LLM_SECONDARY_KEY"):
        try:
            import httpx
            async with httpx.AsyncClient(timeout=8) as h:
                r = await h.post(str(os.getenv("LLM_SECONDARY_BASE_URL",""))+"/chat/completions",
                  json={"model":"fallback","messages":[{"role":"user","content":prompt[:6000]}]},
                  headers={"Authorization":"Bearer "+str(os.getenv("LLM_SECONDARY_KEY"))})
                out = r.json()
        except Exception: out = None
    dt=(time.time()-t0)*1000; LEDGER["latency_ms"].append(dt); LEDGER["latency_ms"]=LEDGER["latency_ms"][-200:]
    if out is None:
        LEDGER["fallbacks"]+=1; out = evidence_first(event, features, prediction, citations)
    else:
        out.setdefault("provider","primary-llm"); LEDGER["tokens_out"]+=len(json.dumps(out))//4
    CACHE[key]=out
    if len(CACHE)>1000: CACHE.pop(next(iter(CACHE)))
    return out
def cost_report():
    lat=sorted(LEDGER["latency_ms"])
    return {"calls":LEDGER["calls"],"fallbacks":LEDGER["fallbacks"],"cache_hits":LEDGER["cache_hits"],
      "tokens_in":LEDGER["tokens_in"],"tokens_out":LEDGER["tokens_out"],
      "cost_estimate_usd":round(LEDGER["tokens_in"]*0.15/1e6+LEDGER["tokens_out"]*0.6/1e6,6),
      "p50_ms":round(lat[len(lat)//2],1) if lat else 0}
