# CURRENT_ARCHITECTURE.md — verified pre-phase state (2026-09-05)

Pipeline: `POST /api/v1/events (:8000)` → validate → enrich → feature-engine
(tumbling/sliding/session, in-process) → heuristic/RF prediction → deterministic
LLM-fallback reasoning + RAG citations → YAML policy decision → audit → lake
bronze/silver/gold + SQLite/Postgres persistence.

Services (:8000 gateway orchestrator, :8001 event-gateway, :8002 features,
:8003 prediction, :8004 reasoning, :8005 decision+HITL, :8006 incidents,
:8007 notifications, :8008 stream-processor, :8009 schema-registry).
Bus: in-memory default w/ dedup+DLQ+replay+audit; Kafka mirror + consumer +
init-topics when KAFKA_BROKERS set. ML: RF fraud v3.2.1 + IsolationForest,
JSON registry, retrain pipeline w/ gates. Frontend: 8 routes, WS live.
Infra: compose (11 services), K8s manifests, Helm chart, 6 Terraform modules
(validated), CI workflow. Tests: 21/21 green.
