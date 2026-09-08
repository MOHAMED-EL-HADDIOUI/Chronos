# NEXT_PHASE_PLAN.md — 13 incremental phases, test after each

1. Contracts v2 (additive fields + fingerprints) → contract tests.
2. Stream operators + watermarks + Flink job (local processor untouched).
3. Feature registry + versioned definitions + lineage.
4. ML interface + LR/GBM/forecaster + MLflow hook + shadow/canary serving.
5. Drift v2 (KS + prediction drift + alerts).
6. LLM v2 (evidence-first, secondary provider, cost ledger).
7. Policy v2 (versions, tenant scope, all/any) + full version stamping.
8. Tenancy middleware + JWT/permissions + tenant-isolation tests.
9. Metrics (Prometheus client) + /ready//live + resilience + DLQ API.
10. Replay v2 + real backtest + simulator v2 + bench tiers + chaos matrix.
11. Frontend v2 (dashboard/events/investigation/graph/model/feature/security).
12. K8s production + Terraform adapters + CI/CD v2 + scans.
13. Docs + ADRs + VERIFICATION_REPORT with real outputs.
