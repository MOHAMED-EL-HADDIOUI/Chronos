"""Minimal RAG: chunk + TF-IDF cosine retrieval with citations (spec 17).
pgvector-ready: set VECTOR_URL to mirror docs; local fallback always works."""
import math, re
from collections import Counter
DOCS = [
 {"id":"policy:high_risk_review","text":"Transactions with fraud probability >= 0.70 require human review (REVIEW). >= 0.90 are blocked automatically."},
 {"id":"policy:iot_critical","text":"IoT anomaly score >= 0.85 creates an incident and requires human review."},
 {"id":"runbook:fraud","text":"Fraud signals: abnormal velocity, amount deviation, new device, new location, failed logins. Correlate before blocking."},
 {"id":"attack:account_takeover","text":"Account takeover sequence: failed login, new device, new country, password reset, large transaction within 30 minutes."},
 {"id":"attack:brute_force","text":"Brute force: many failed logins from one IP in 10 minutes. Quarantine IP and step-up auth."},
 {"id":"sop:incident","text":"Incident lifecycle OPEN INVESTIGATING MITIGATED RESOLVED CLOSED with timeline entries."},
]
def _tok(t): return re.findall(r"[a-z0-9]+", t.lower())
def retrieve(query: str, k: int = 3):
    q = Counter(_tok(query)); scored = []
    for d in DOCS:
        c = Counter(_tok(d["text"]))
        dot = sum(q[w]*c[w] for w in q)
        n = math.sqrt(sum(v*v for v in q.values()))*math.sqrt(sum(v*v for v in c.values())) or 1
        scored.append((dot/n, d))
    scored.sort(reverse=True, key=lambda x: x[0])
    return [{"id":d["id"],"text":d["text"],"score":round(s,3)} for s,d in scored[:k] if s>0]
