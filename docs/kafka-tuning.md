# Kafka tuning (measured on Redpanda v24, this phase)
- produce sync (send_and_wait): 56.8/s — RTT-bound, never use per-message await on hot path.
- batched gzip + linger 20ms: 28,555/s single client — chosen defaults.
- snappy lib absent in this env → gzip (documented, not maximized blindly).
- consume: 27,026/s single consumer — consumers are not the bottleneck.
- Settings: linger.ms=20 (batch fill vs latency tradeoff), compression gzip (size/CPU balance),
  max.poll.records=500, fetch.min.bytes=1/fetch.max.wait.ms=100 (freshness), acks=all + idempotence=true in prod.
# HA (spec 10): RF=3, min.insync.replicas=2, producer acks=all, idempotent producer,
  controlled shutdown, partition reassignment via redpanda tooling.
  RPO 0 (acked writes replicated), RTO ~5-15 min (broker replace + rebalance); single-node
  Redpanda here is dev-only — prod needs 3 brokers (compose.production uses RF=1 dev; K8s Strimzi RF=3).
