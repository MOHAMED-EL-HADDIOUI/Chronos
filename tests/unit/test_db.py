import asyncio
import os
import sys
import tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../packages"))
_TDB = os.path.join(tempfile.gettempdir(), "test_chronos.db")
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///" + _TDB.replace("\\", "/")
from chronos_common import db
def test_db_roundtrip():
    asyncio.run(db.init_db())
    asyncio.run(db.save_decision("t","tr","ev","ALLOW","p",0.5,"AUTO"))
    asyncio.run(db.save_audit("t","who","what","tr"))
    asyncio.run(db.dispose())
    import time as _t
    assert os.path.exists(_TDB)
    for _ in range(10):
        try:
            os.remove(_TDB)
            try: os.remove(_TDB + "-journal")
            except OSError: pass
            try: os.remove(_TDB + "-wal")
            except OSError: pass
            break
        except PermissionError: _t.sleep(0.5)
