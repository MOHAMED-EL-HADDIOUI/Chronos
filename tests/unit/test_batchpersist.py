"""Regression: batch persistence path must exist and write (missed AttributeError once)."""
import asyncio
import os
import sys
import tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../packages"))
_TDB = os.path.join(tempfile.gettempdir(), "test_batchpersist.db")
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///" + _TDB.replace("\\", "/")
def test_batch_buffers_exist():
    from chronos_common import audit_batch as ab
    assert isinstance(ab.BUF, list) and isinstance(ab.BUFD, list)
    n_d, n_a = len(ab.BUFD), len(ab.BUF)
    ab.BUFD.append({"tenant": "t", "trace": "tr", "event": "e", "action": "ALLOW",
                    "policy": "p", "conf": 0.5, "human": "AUTO"})
    ab.record_sync({"tenant": "t", "who": "w", "what": "x", "trace_id": "tr"})
    assert len(ab.BUFD) == n_d + 1 and len(ab.BUF) == n_a + 1
    del ab.BUFD[n_d:]
    del ab.BUF[n_a:]
def test_decision_batch_writes():
    from chronos_common import db
    db.URL = "sqlite+aiosqlite:///" + _TDB.replace("\\", "/")
    db._engine = None
    db._S = None
    asyncio.run(db.init_db())
    asyncio.run(db.save_decision_batch([{"tenant": "t", "trace": "tr2", "event": "e2",
                                         "action": "REVIEW", "policy": "p", "conf": 0.8, "human": "PENDING"}]))
    asyncio.run(db.dispose())
    assert os.path.exists(_TDB)
    os.remove(_TDB)
