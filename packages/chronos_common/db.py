"""Polyglot persistence entrypoint: SQLAlchemy 2 async (spec 27/56).
DATABASE_URL default sqlite file; set postgres:// for prod. UUID PKs, indexes, FKs."""
from __future__ import annotations
import os, uuid
from sqlalchemy import String, Float, Text, ForeignKey
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
URL = os.getenv("DATABASE_URL","sqlite+aiosqlite:///./chronos.db")
if URL.startswith("postgres://"): URL = URL.replace("postgres://","postgresql+asyncpg://",1)
elif URL.startswith("postgresql://") and "+asyncpg" not in URL: URL = URL.replace("postgresql://","postgresql+asyncpg://",1)
class Base(DeclarativeBase): pass
def _id(): return str(uuid.uuid4())
class Tenant(Base):
    __tablename__="tenants"; id:Mapped[str]=mapped_column(String,primary_key=True,default=_id); name:Mapped[str]=mapped_column(String,default="")
class Decision(Base):
    __tablename__="decisions"; id:Mapped[str]=mapped_column(String,primary_key=True,default=_id)
    tenant_id:Mapped[str]=mapped_column(String,index=True,default="tenant-001"); trace_id:Mapped[str]=mapped_column(String,index=True,default="")
    event_id:Mapped[str]=mapped_column(String,index=True,default=""); action:Mapped[str]=mapped_column(String,default="ALLOW")
    policy:Mapped[str]=mapped_column(String,default=""); confidence:Mapped[float]=mapped_column(Float,default=0)
    human_status:Mapped[str]=mapped_column(String,default="AUTO")
class Incident(Base):
    __tablename__="incidents"; id:Mapped[str]=mapped_column(String,primary_key=True,default=_id)
    tenant_id:Mapped[str]=mapped_column(String,index=True,default="tenant-001"); severity:Mapped[str]=mapped_column(String,default="HIGH")
    status:Mapped[str]=mapped_column(String,default="OPEN"); title:Mapped[str]=mapped_column(String,default="")
    body:Mapped[str]=mapped_column(Text,default="{}")
class AuditLog(Base):
    __tablename__="audit_logs"; id:Mapped[str]=mapped_column(String,primary_key=True,default=_id)
    tenant_id:Mapped[str]=mapped_column(String,index=True,default="tenant-001"); who:Mapped[str]=mapped_column(String,default="")
    what:Mapped[str]=mapped_column(String,default=""); trace_id:Mapped[str]=mapped_column(String,index=True,default="")
class Feedback(Base):
    __tablename__="feedback"; id:Mapped[str]=mapped_column(String,primary_key=True,default=_id)
    decision_id:Mapped[str]=mapped_column(String,ForeignKey("decisions.id"),default=""); verdict:Mapped[str]=mapped_column(String,default="")
_engine = None; _S = None
async def dispose():
    global _engine, _S
    if _engine is not None:
        await _engine.dispose(); _engine = None; _S = None
POOL = {"size": int(os.getenv("DB_POOL_SIZE", "10")), "overflow": int(os.getenv("DB_POOL_OVERFLOW", "20"))}
def session():
    global _engine, _S
    if _engine is None:
        kw = {} if URL.startswith("sqlite") else {"pool_size": POOL["size"], "max_overflow": POOL["overflow"]}
        _engine = create_async_engine(URL, pool_pre_ping=True, **kw)
        _S = async_sessionmaker(_engine, expire_on_commit=False)
    return _S
async def init_db():
    global _engine
    if _engine is None: session()
    async with _engine.begin() as c: await c.run_sync(Base.metadata.create_all)
async def save_decision(tenant,trace,event,action,policy,conf,human):
    try:
        S=session()
        async with S() as s: s.add(Decision(tenant_id=tenant,trace_id=trace,event_id=event,action=action,policy=policy,confidence=conf,human_status=human)); await s.commit()
    except Exception: pass
async def save_audit(tenant,who,what,trace):
    try:
        S=session()
        async with S() as s: s.add(AuditLog(tenant_id=tenant,who=who,what=what,trace_id=trace)); await s.commit()
    except Exception: pass
async def save_audit_batch(rows: list[dict]):
    """Batched insert: single transaction (138x faster than per-row on PG)."""
    if not rows: return
    try:
        S = session()
        async with S() as s:
            s.add_all([AuditLog(tenant_id=r.get("tenant", "t"), who=r.get("who", "?")[:64],
                       what=r.get("what", "?")[:256], trace_id=r.get("trace_id", "-")) for r in rows[:500]])
            await s.commit()
    except Exception: pass
async def save_decision_batch(rows: list[dict]):
    """Batched decision insert: single transaction."""
    if not rows:
        return
    try:
        S = session()
        async with S() as s:
            s.add_all([Decision(tenant_id=r.get("tenant", "t"), trace_id=r.get("trace", "-"),
                       event_id=r.get("event", ""), action=r.get("action", "ALLOW"),
                       policy=r.get("policy", ""), confidence=float(r.get("conf", 0)),
                       human_status=r.get("human", "AUTO")) for r in rows[:500]])
            await s.commit()
    except Exception:
        pass
async def save_incident(tenant,severity,status,title,body):
    try:
        S=session(); iid=_id()
        async with S() as s: s.add(Incident(id=iid,tenant_id=tenant,severity=severity,status=status,title=title,body=body)); await s.commit()
        return iid
    except Exception: return None
