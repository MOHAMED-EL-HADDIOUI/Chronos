import asyncio,sys,os; sys.path.insert(0, os.path.join(os.path.dirname(__file__),"../../packages"))
os.environ["API_KEY"]="chronos-dev-key"
from chronos_common.rbac import require_role
def test_admin_allows():
    dep = require_role("ADMIN")
    assert asyncio.run(dep("chronos-dev-key","ADMIN"))["role"]=="ADMIN"
def test_viewer_denied_admin():
    import pytest; from fastapi import HTTPException
    with pytest.raises(HTTPException): asyncio.run(require_role("ADMIN")("chronos-dev-key","VIEWER"))
