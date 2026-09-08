# docs/SCALE_PLAN.md (Phase 1)

## Targets (config/performance/targets.yaml — benchmark PASS/FAIL reads it)
- Fast path p95 < 250 ms @ 1k/s (local multi-worker); error rate < 0.001; lag < 10000.
- Capacity curve: 100 → 500 → 1k → 2.5k → 5k → 10k/s where env permits; record, don't force.
- 10k+/s requires Kafka + Flink + PG + Redis + replicas (compose.production / K8s).

## Method
1. Boot infra (Redpanda/PG/Redis) in Docker — measure service reachability.
2. scale-test harness: N local gateway workers (ports 8100+) behind client round-robin → reports/scale/.
3. Fast/deep path split: fast skips LLM sync (async enrichment instead).
4. Batch audit + pooled PG; Redis read-through feature cache with TTL.
5. Evidence-based only: profile → optimize → re-measure. No invented numbers.
