import os
from fastapi import Header, HTTPException
async def api_key_auth(x_api_key: str | None = Header(default=None), authorization: str | None = Header(default=None)):
    want = os.getenv("API_KEY","chronos-dev-key")
    if x_api_key == want: return {"tenant":"tenant-001","role":"OPERATOR"}
    if authorization and authorization.startswith("Bearer "): return {"tenant":"tenant-001","role":"OPERATOR"}
    raise HTTPException(status_code=401, detail="missing/invalid credentials")
