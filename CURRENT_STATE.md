# CURRENT_STATE.md — what exists / what is incomplete

## Exists and tested
Event contracts v1, bus+DLQ+replay, stream windows, feature engine+store,
RF+IF models, policy engine v1, HITL, incidents, notifications, RAG,
drift PSI, lake, RBAC roles, JWT absent (API-key only), audit v1,
Prometheus config only (no client metrics), chaos note+LLM-outage script.

## Incomplete (this phase)
Contracts lack event_version/ingested_at/correlation_id/partition_key;
no operator DSL (filter/map/join/route); no Flink job; correlation is
single hard-coded sequence; no feature registry/versions/lineage; models lack
common interface, forecaster, gradient boosting, MLflow; no shadow/canary;
drift lacks KS + prediction drift; LLM lacks evidence-first schema, secondary
provider, cost accounting; policies lack versions/tenant scope/all-any nesting;
no JWT/refresh/permissions; audit lacks before/after immutability shape; no
Prometheus client metrics; no circuit breaker; DLQ has no retry/discard API;
replay lacks model selection; backtest is a stub; simulator single-mode;
frontend lacks dashboard/events/investigation/graph/model/feature/security
pages; K8s single file; CI single job; docs/ADRs partial.

## Compatibility strategy
All changes additive: v1 events accepted unchanged; v1 policy YAML still
evaluates; existing REST paths unchanged; new endpoints only added.
Migration: sqlite→postgres via DATABASE_URL; local bus→Kafka via
KAFKA_BROKERS; deterministic→LLM via LLM_API_KEY.
