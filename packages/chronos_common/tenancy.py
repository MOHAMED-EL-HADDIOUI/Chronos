"""Tenant context middleware + scoped queries (spec 25)."""
from fastapi import Header, HTTPException
async def tenant_ctx(x_api_key: str | None = Header(default=None), x_tenant: str | None = Header(default=None),
                     authorization: str | None = Header(default=None)):
    import os
    from .auth import verify
    tenant = "tenant-001"; role="OPERATOR"
    if authorization and authorization.startswith("Bearer "):
        claims = verify(authorization[7:])
        if not claims: raise HTTPException(401,"bad token")
        tenant, role = claims.get("tenant","tenant-001"), claims.get("role","OPERATOR")
    elif x_api_key == os.getenv("API_KEY","chronos-dev-key"):
        tenant = x_tenant or "tenant-001"
    else: raise HTTPException(401,"missing credentials")
    return {"tenant":tenant,"role":role}
def scope(items: list, tenant: str): return [i for i in items if str(i.get("tenant_id",tenant))==tenant]
