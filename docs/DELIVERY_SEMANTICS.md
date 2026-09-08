# Delivery semantics (honest)
- Bus: at-least-once + idempotent consumers + dedup + DLQ. Exactly-once is NOT claimed.
- Kafka prod: at-least-once; EOS transactions out of scope for v1.
- Actions: idempotency keys; retries safe.
- LLM: at-most-once per prompt hash (cache); fallback deterministic.
