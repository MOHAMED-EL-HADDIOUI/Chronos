"""RBAC roles: ADMIN > ML_ENGINEER > DATA_ENGINEER > ANALYST > OPERATOR > VIEWER (spec 32)."""
from fastapi import Header, HTTPException
RANK = {"VIEWER":0,"OPERATOR":1,"ANALYST":2,"DATA_ENGINEER":3,"ML_ENGINEER":4,"ADMIN":5}
def require_role(*allowed):
    async def dep(x_api_key: str | None = Header(default=None), x_role: str | None = Header(default=None)):
        import os
        if x_api_key != os.getenv("API_KEY","chronos-dev-key"): raise HTTPException(401,"bad credentials")
        role = (x_role or "OPERATOR").upper()
        if role not in RANK: raise HTTPException(403,"unknown role")
        if allowed and role not in allowed and not (role=="ADMIN"):
            raise HTTPException(403, f"role {role} not allowed")
        return {"role":role,"tenant":"tenant-001"}
    return dep
