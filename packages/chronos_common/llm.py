"""LLM provider abstraction with guardrails (spec 16/52/67).
OpenAI-compatible HTTP when LLM_API_KEY set; else None (caller uses deterministic fallback).
Guards: PII mask, token budget (truncate), 8s timeout, 1 retry, JSON-only, audit logged by caller."""
from __future__ import annotations
import os
from .pii import mask_pii
PROMPT = """You are a SOC analyst assistant. Given EVENT, FEATURES, ML PREDICTION and RETRIEVED CONTEXT, output STRICT JSON only: {"risk_assessment": "LOW|MEDIUM|HIGH", "summary": str, "evidence": [str], "recommended_actions": [str], "confidence": 0..1, "requires_human_review": bool}. Never invent numbers; use only given evidence."""
def build_prompt(event, features, prediction, context) -> str:
    blob = f"EVENT={event}\nFEATURES={features}\nPREDICTION={prediction}\nCONTEXT={context}"
    blob = mask_pii(blob)
    return (PROMPT + "\n" + blob)[:6000]  # token budget
async def generate(event, features, prediction, context) -> dict | None:
    key = os.getenv("LLM_API_KEY",""); base = os.getenv("LLM_BASE_URL","https://api.openai.com/v1"); model = os.getenv("LLM_MODEL","gpt-4o-mini")
    if not key: return None
    import httpx, json
    body = {"model":model,"messages":[{"role":"user","content":build_prompt(event,features,prediction,context)}],"response_format":{"type":"json_object"},"max_tokens":600}
    for _ in range(2):
        try:
            async with httpx.AsyncClient(timeout=8) as h:
                r = await h.post(f"{base}/chat/completions", json=body, headers={"Authorization":f"Bearer {key}"})
                r.raise_for_status()
                return json.loads(r.json()["choices"][0]["message"]["content"])
        except Exception: continue
    return None
