# Cost model (measured vs estimated vs cloud-specific)
- Measured: HGB 2.1 ms CPU/ev; PG 0.073 ms/row batched; Kafka negligible at these rates.
- Estimated (finops.json, NOT bills): compute $0.004 + kafka $0.001 + storage $0.0005 per 1k events;
  LLM $0.21/1k calls (fallback path costs ~$0).
- Cloud-specific: see docs/cloud/aws.md (MSK+S3 dominate). Re-measure per deployment.
