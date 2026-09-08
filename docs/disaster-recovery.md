# DR: RPO/RTO
Kafka (RPO 0 w/ replication in prod, RTO 15m re-deploy+replay), Postgres (PITR, RPO 5m, RTO 30m), Redis (RPO best-effort, rebuild from lake), object storage (versioned, RPO 0), registry (git + artifacts backup), LLM (fallback deterministic, RTO 0). Restore order: bus → db → features → models → services; replay bronze to rebuild gold.
