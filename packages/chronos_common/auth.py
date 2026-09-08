"""JWT + API keys + refresh + explicit permissions (spec 26).
Roles: ADMIN ENGINEER ML_ENGINEER ANALYST OPERATOR AUDITOR VIEWER."""
import os, time, uuid
PERMS = {"ADMIN":["*"],"ENGINEER":["model:read","policy:write","incident:manage","audit:read"],
 "ML_ENGINEER":["model:read","model:deploy","audit:read"],"ANALYST":["incident:manage","audit:read","decision:override"],
 "OPERATOR":["incident:manage"],"AUDITOR":["audit:read"],"VIEWER":[]}
def _secret(): return os.getenv("JWT_SECRET","change-me")
def issue(sub, role="OPERATOR", tenant="tenant-001", ttl=3600):
    from jose import jwt
    now=int(time.time()); jti=uuid.uuid4().hex
    return {"access":jwt.encode({"sub":sub,"role":role,"tenant":tenant,"exp":now+ttl,"jti":jti},_secret(),algorithm="HS256"),
            "refresh":jwt.encode({"sub":sub,"type":"refresh","exp":now+7*86400,"jti":jti},_secret(),algorithm="HS256")}
REVOKED: dict = {}
def rotate(refresh_token: str):
    c = verify(refresh_token)
    if not c or c.get("type") != "refresh" or c.get("jti") in REVOKED: return None
    REVOKED[c["jti"]] = time.time() + 7 * 86400  # rotation: old refresh dies
    return issue(c["sub"], "OPERATOR", "tenant-001")
def verify(token):
    from jose import jwt, JWTError
    try:
        c = jwt.decode(token,_secret(),algorithms=["HS256"])
        if c.get("jti") in REVOKED: return None
        return c
    except JWTError: return None
def can(role, perm): return perm in PERMS.get(role,[]) or "*" in PERMS.get(role,[])
