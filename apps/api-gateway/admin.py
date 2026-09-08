"""Admin console backend: tenants/users/api-keys/policies/connectors (spec 38)."""
from fastapi import APIRouter, Depends
from chronos_common.rbac import require_role
r = APIRouter()
TENANTS=[{"id":"tenant-001","name":"Acme"}]; USERS=[{"id":"u1","role":"ANALYST"}]; KEYS=[{"prefix":"chronos-dev","role":"OPERATOR"}]
@r.get("/api/v1/admin/tenants")
async def t(ctx=Depends(require_role("ADMIN","OPERATOR","ANALYST","VIEWER"))): return {"tenants":TENANTS}
@r.get("/api/v1/admin/policies")
async def p(ctx=Depends(require_role("ADMIN","ANALYST","OPERATOR","VIEWER"))):
    import yaml; return yaml.safe_load(open("config/policies.yaml"))
@r.get("/api/v1/admin/connectors")
async def c(ctx=Depends(require_role("ADMIN","OPERATOR"))):
    return {"connectors":["slack","email","webhook","sms","rest","ticketing"]}
