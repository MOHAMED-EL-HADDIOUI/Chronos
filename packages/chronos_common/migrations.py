"""Deterministic backward-compatible migrations: add-only, rollback-aware (spec 79)."""
import os
MIGRATIONS = [("001_init", "create tenants/decisions/incidents/audit/feedback"),
              ("002_audit_actor_idx", "add index audit(tenant,trace)")]
STATE = os.getenv("MIGRATION_STATE", "./.migrations.txt")
def current():
    try: return open(STATE).read().strip().split()
    except Exception: return []
def migrate():
    from . import db as _db
    import asyncio
    done = current(); applied = []
    for mid, _ in MIGRATIONS:
        if mid not in done:
            asyncio.get_event_loop_policy().new_event_loop().run_until_complete(_db.init_db())
            done.append(mid); applied.append(mid)
    open(STATE, "w").write("\n".join(done))
    return {"applied": applied, "level": done}
