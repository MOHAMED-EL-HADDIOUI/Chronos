# SLO/SLI (spec 48/49)
- Availability: gateway 99.9%, prediction 99.9%, decision 99.9% (30d window).
- Latency fast path: p95 < 250 ms @ rated load; deep path p95 < 8 s (LLM-budgeted).
- Streaming: consumer lag < 10k, freshness < 60 s.
- ML: inference success > 99.9%. LLM: fallback rate < 5%, timeout rate < 1%.
- Error budget: 0.1% decisions; burn-rate alerts in alerts.yml. Measured values in VERIFICATION_REPORT_V2.md.
