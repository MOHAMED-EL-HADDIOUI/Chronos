"""Postgres batch-write bench: per-row vs executemany (spec 24/57)."""
import asyncio, time
async def main():
    try: import asyncpg
    except ImportError: print("asyncpg missing: pip install asyncpg"); return
    c = await asyncpg.connect("postgresql://chronos:chronos@127.0.0.1:55433/chronos")
    await c.execute("CREATE TABLE IF NOT EXISTS bench_audit(id serial primary key, v text)")
    t = time.time()
    for i in range(200): await c.execute("INSERT INTO bench_audit(v) VALUES($1)", f"v{i}")
    per = (time.time()-t)/200*1000
    t = time.time()
    await c.executemany("INSERT INTO bench_audit(v) VALUES($1)", [(f"b{i}",) for i in range(200)])
    bat = (time.time()-t)/200*1000
    print({"per_row_ms": round(per,3), "batched_per_row_ms": round(bat,3), "speedup": round(per/max(bat,1e-6),1)})
    await c.execute("DROP TABLE bench_audit"); await c.close()
asyncio.run(main())
