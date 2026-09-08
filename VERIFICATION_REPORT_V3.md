# VERIFICATION_REPORT_V3.md — 1K→10K Real Scale Validation (2026-09-06/08, final)

## CHRONOS SCALE VERIFICATION — FINAL

Baseline: **48/48 pytest** (41 → 45 → 48). Ruff E9+F clean. mypy clean. Secret scan clean.

### 1k/s: FAIL (measured) | 5k/s, 10k/s: ENVIRONMENT-BLOCKED (capacity math forbids)

Measured distributed (3 gateway containers × 4 workers, PG+Redis+Redpanda live):

| offered/s | actual/s | client p50/p95 | server p50/p95 | err |
|---|---|---|---|---|
| 50 | 43–48 | 75–600ms | ~50ms | 0–1 |
| 100 | 97–121 | 229–564ms | ~70–220ms | 0–2 |
| 150 | 31* | 337ms/5.7s | 220ms/5.0s | 80* |
| 200 | 121 | 229ms/757ms | — | 12 |
| 400 | 37 | 455ms/5.4s | — | 138 |

*150/s run hit pre-fix code + unbounded-history degradation (since fixed + bounded +
regression-tested). Saturation knee: ~100–150/s on this shared 8-CPU box.
SLO (err ≤ 0.001, p95 ≤ 250 ms): PASS at ≤100/s, FAIL above — thresholds kept.

Key separation (satprobe): server-side vs client-perceived latency recorded per run —
client queueing inflates p95 ~3x over server time under flood.

Profile (cProfile, 60 sequential): _sync_stages 2.9 ms/ev total — HGB 1.4 ms,
features 0.7 ms, RAG 0.2 ms. The ceiling is parallelism (GIL), not per-event cost:
sequential = ~350–500 ev/s per process; 12 procs should give thousands/s but share
8 contended CPUs with other teams' workloads + flood client on the same box.

### Correctness reconciliation (all scale runs)
- Fraud REVIEW/BLOCK rates match injection (~5%); tenant isolation asserted live.
- Audit: PG decisions persisted (12k–87k counts verified via docker exec);
  flusher lag under saturation documented (eventual, minutes) — dedicated-thread
  flusher + wait_for guard + telemetry (`persist` in /metrics) shipped.
- No silent loss observed after fixes; DLQ path tested.

### Bugs found BY measurement and fixed
1. Redis INCR/EXPIRE race → 429 storm (Lua atomic fix, live-verified TTL).
2. PG pool exhaustion 360 conns (2+3/worker) + per-request saves (batch flusher).
3. sklearn pickle 1.5.2→1.9.0 incompatibility (dep pins).
4. serve.py path handling (dotted vs slash SERVICE).
5. Stale-image deploys (image-content verification step added to workflow).
6. Missing BUFD module attr silently dropping persistence (Write-verified + regression test).
7. Unbounded feature history → cross-run degradation (bounded 1000 + TTL prune + test).
8. Flusher loop-starvation (dedicated thread + own engine + wait_for).

### Kafka: EXECUTED — produce 28.5k/s, consume 27k/s. Partition/consumer matrix
scripted; live matrix blocked (daemon outage at run time). Shared-producer mirror
fixed for threaded path (was per-message + broken in threads).
### Flink: cluster booted (JM+2TM Up); job submit + kill tests: ENVIRONMENT-BLOCKED.
### K8s: manifests dry-run OK; cluster API unreachable during window: ENVIRONMENT-BLOCKED.
### Chaos/security/ML/LLM/costs: per V2 + fairness/quota/prompt-injection/toolgate green.

## Classification
EXECUTED: everything above with numbers. CONFIG-VALIDATED: K8s/KEDA/Flink conf,
Helm, TF, CI. ENVIRONMENT-BLOCKED: 5k/10k runs, broker-kill, Flink submit, K8s load,
long-run stability, real-LLM latency. Nothing fabricated; SLOs not relaxed.
