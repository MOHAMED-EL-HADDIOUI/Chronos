# docs/PRODUCTION_GAP_ANALYSIS.md (Phase 1 — from audit + measurements)

## Measured baseline (this box: Win11, 8 CPU, Python 3.12, single uvicorn worker)
- 32/32 pytest green. Server-side p50 ~14–22 ms/event. Flood: ~18–27 ev/s, p50 ~310–380 ms.
- Hot path profile: features ~30 ms (first-import incl.), lake 3×~9 ms, HGB infer ~3 ms (first call ~2 s OpenMP init → startup warmup added), RAG ~17 ms cold.
- Concurrency root cause: sync stages blocked the loop → moved to worker threads (keeps /health + WS responsive under load).

## Bottlenecks / SPOFs
- Single gateway process, single worker; no LB → compose.production adds gateway x3 + services xN.
- In-memory bus default (Kafka env-gated); SQLite file (Postgres env-gated); per-event lake + audit writes.
- No replicas/PDB outside manifests; no KEDA; Flink single job file, no cluster running.
- Frontend polls 3 s, renders ≤100 rows; no virtualization/sampling yet.
- LLM real-provider latency unmeasured (no key) — fallback path measured only.
- Kafka/Flink/Postgres/Redis/OpenSearch/MinIO composed but never booted here until now.

## Classification
code-verified: pipeline, policies, tenancy, DLQ, replay, backtest, chaos(matrix), metrics.
configuration-verified: compose, K8s manifests, Helm, Terraform, CI.
environment-blocked (until this phase): multi-replica runs, Kafka-backed runs, PG/Redis runs.
