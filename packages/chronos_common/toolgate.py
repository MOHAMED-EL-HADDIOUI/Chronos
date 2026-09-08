"""Tool authorization: LLM recommendation -> policy validation -> authorization -> execution (spec 46).
LLM can never trigger production actions directly; allowlist enforced deterministically."""
ALLOWED = {"ALLOW", "REVIEW", "BLOCK", "CREATE_INCIDENT", "NOTIFY_SOC", "NOTIFY_ANALYST", "STEP_UP_AUTH", "ALLOW_LOW"}
def authorize(recommended: str, policy_action: str) -> dict:
    if recommended not in ALLOWED: return {"authorized": False, "reason": "not-allowlisted"}
    if recommended in ("BLOCK", "CREATE_INCIDENT") and policy_action not in ("BLOCK", "CREATE_INCIDENT", "REVIEW"):
        return {"authorized": False, "reason": "policy-denied"}
    return {"authorized": True, "action": policy_action}
