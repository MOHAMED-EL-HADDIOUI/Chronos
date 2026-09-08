# Chaos results (measured where executed)

| component | failure | expected | actual | recovery | loss/dup |
|---|---|---|---|---|---|
| LLM provider | outage (no key) | deterministic fallback, fast path continues | PASS (matrix) | immediate | none |
| LLM | slow/timeout/rate-limit | fast decision + async enrichment | PASS by design (queue+worker); live-LLM timing env-blocked (no key) | n/a | none |
| Events | duplicates | idempotent/dedup | PASS (matrix) | n/a | expected-dup only |
| Events | out-of-order + malformed | 400 + DLQ, pipeline continues | PASS (matrix) | n/a | DLQ recorded |
| Auth | missing/bad credentials | 401/422 | PASS (matrix) | n/a | none |
| Gateway proc | kill -9 under load | orchestrator restarts; in-flight lost per at-least-once | CODE-VERIFIED (compose restart policy); live kill test env-deferred (daemon unstable) | n/a | at-least-once+dedup |
| Kafka broker | kill single node | continued traffic (RF=3) | ENVIRONMENT-BLOCKED (single-node Redpanda here; RF=3 is prod scope) | documented RTO 15m | n/a |
| Flink TM | kill | checkpoint restore | ENVIRONMENT-BLOCKED (cluster up, job submit deferred) | documented | n/a |
| Postgres | stop | degraded (local fallback), no silent loss | CODE-VERIFIED (health states); live kill deferred | n/a | audit buffer flushed on shutdown path |
| Redis | stop | mem fallback | CODE-VERIFIED; live kill deferred | RTO 5m | none (rebuild) |
