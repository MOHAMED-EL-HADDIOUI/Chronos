"""Deterministic auto-rollback controller (spec 65): metric thresholds only, never LLM."""
def should_rollback(metrics: dict, thresholds: dict) -> dict:
    reasons = []
    if metrics.get("error_rate", 0) > thresholds.get("error_rate", 0.01): reasons.append("error_rate")
    if metrics.get("p95_ms", 0) > thresholds.get("p95_ms", 500): reasons.append("latency")
    if metrics.get("f1", 1) < thresholds.get("f1", 0.7): reasons.append("quality")
    return {"rollback": bool(reasons), "reasons": reasons}
