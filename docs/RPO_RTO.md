# RPO/RTO targets
- Kafka: RPO 0 (acks=all, RF=3 prod) / RTO 15m.
- Postgres: RPO 5m (WAL/PITR) / RTO 30m (restore + replay bronze).
- Redis: RPO best-effort (AOF) / RTO 5m (rebuild online features from recent events).
- Flink: RPO = checkpoint interval 60s / RTO 10m (savepoint restore).
- ML artifacts/MLflow: RPO 0 (immutable object storage) / RTO 10m.
- Policies: git-backed, RPO 0 / RTO 5m. Audit: RPO 0 (Kafka audit topic + batch DB writer).
