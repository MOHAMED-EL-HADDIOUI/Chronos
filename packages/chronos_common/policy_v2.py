"""Versioned tenant-scoped policy engine: all/any nesting, severity, human_approval.
v1 YAML shape still evaluates (backward compat). LLM output can never bypass: policy runs after, deterministic."""
from __future__ import annotations
import os
OPS = {">":lambda a,b:a>b,"<":lambda a,b:a<b,">=":lambda a,b:a>=b,"<=":lambda a,b:a<=b,"==":lambda a,b:a==b,"IN":lambda a,b:a in b,"BETWEEN":lambda a,b:b[0]<=a<=b[1]}
_CACHE = {"mt": 0.0, "policies": None}
def _load():
    fp = os.path.join(os.path.dirname(__file__),"../../config/policies_v2.yaml")
    mt = os.path.getmtime(fp)
    if _CACHE["policies"] is None or mt != _CACHE["mt"]:
        with open(fp) as f:
            _CACHE.update({"policies": __import__("yaml").safe_load(f)["policies"], "mt": mt})
    return _CACHE["policies"]
def _val(cond, feats):
    f = cond["field"].split(".")[-1]
    try: return float(feats.get(f,0))
    except Exception: return feats.get(f,0)
def _match(cond, feats) -> bool:
    if "all" in cond: return all(_match(c,feats) for c in cond["all"])
    if "any" in cond: return any(_match(c,feats) for c in cond["any"])
    op = OPS.get(cond["operator"], lambda a,b: False)
    v = cond["value"]
    try: return bool(op(_val(cond,feats), float(v)))
    except Exception: return bool(op(_val(cond,feats), v))
def evaluate(feats: dict, tenant: str):
    for p in _load():
        scope = p.get("tenants",["*"])
        if tenant not in scope and "*" not in scope: continue
        cond = p.get("conditions",{})
        ok = _match({"all":cond},feats) if isinstance(cond,list) else _match(cond,feats)
        if ok: return p
    return {"id":"default_allow","version":1,"outcome":{"action":"ALLOW"},"human_approval":False}
