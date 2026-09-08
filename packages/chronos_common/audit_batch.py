"""Batched persistence: bus-audit stays synchronous; DB writes flush every 2s (spec 25/57).
Both audit logs (BUF) AND decisions (BUFD) go through buffers — zero per-request PG roundtrips.
Flush runs on a DEDICATED THREAD (not the serving event loop) so saturation can never
starve persistence; uses its own DB engine (never shares the serving loop's engine)."""
import asyncio
import threading
BUF: list = []
BUFD: list = []
TASK = None
STAT = {"flushes": 0, "audit_rows": 0, "decision_rows": 0, "errors": 0, "last_error": ""}
_FLUSH_ENGINE = None
def _engine():
    global _FLUSH_ENGINE
    if _FLUSH_ENGINE is None:
        from . import db as _db
        import sqlalchemy.ext.asyncio as _sa
        url = _db.URL
        kw = {} if url.startswith("sqlite") else {"pool_size": 2, "max_overflow": 2, "pool_timeout": 10}
        _FLUSH_ENGINE = _sa.create_async_engine(url, pool_pre_ping=True, **kw)
    return _FLUSH_ENGINE
async def _flush_once():
    from . import db as _db
    from sqlalchemy.ext.asyncio import async_sessionmaker
    batch, BUF[:] = BUF[:], []
    batchd, BUFD[:] = BUFD[:], []
    if not batch and not batchd:
        return (0, 0)
    S = async_sessionmaker(_engine(), expire_on_commit=False)
    try:
        async with S() as s:
            if batch:
                s.add_all([_db.AuditLog(tenant_id=r.get("tenant", "t"), who=r.get("who", "?")[:64],
                           what=r.get("what", "?")[:256], trace_id=r.get("trace_id", "-")) for r in batch[:1000]])
            if batchd:
                s.add_all([_db.Decision(tenant_id=r.get("tenant", "t"), trace_id=r.get("trace", "-"),
                           event_id=r.get("event", ""), action=r.get("action", "ALLOW"),
                           policy=r.get("policy", ""), confidence=float(r.get("conf", 0)),
                           human_status=r.get("human", "AUTO")) for r in batchd[:1000]])
            await s.commit()
        STAT["flushes"] += 1
        STAT["audit_rows"] += len(batch)
        STAT["decision_rows"] += len(batchd)
    except Exception as e:
        STAT["errors"] += 1
        STAT["last_error"] = f"{type(e).__name__}: {str(e)[:200]}"
    return (len(batch), len(batchd))
def _thread_main():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    while True:
        try:
            loop.run_until_complete(asyncio.wait_for(_flush_once(), timeout=25.0))
        except Exception as e:
            STAT["errors"] += 1
            STAT["last_error"] = f"flush-loop: {type(e).__name__}: {str(e)[:150]}"
        finally:
            import time as _t
            _t.sleep(2.0)
def start():
    global TASK
    if TASK is None or not TASK.is_alive():
        TASK = threading.Thread(target=_thread_main, daemon=True)
        TASK.start()
def record_sync(entry: dict):
    from . import bus
    bus.audit(entry)
    BUF.append(entry)
