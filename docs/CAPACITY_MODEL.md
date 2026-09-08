# Capacity model (measured where stated, else extrapolated and marked)
## Measured unit capacities (this box, Win11/8CPU, single worker unless noted)
- Gateway replica (4 workers, container): TBD re-measure post batch-persist (prior: ~7/s/replica pre-fix).
- ML HGB: 2.1 ms/ev single, 0.095 ms/ev batched-32.
- Kafka/Redpanda: produce 28.5k/s, consume 27k/s (not the bottleneck).
- PG audit batched: 0.073 ms/row.
## Tiered-model option (measured, default unchanged)
- MODEL_PRIMARY=fraud-lr: 0.078 ms/ev vs HGB ~2–3 ms (30x), quality F1 0.943 vs 0.997.
- Recommended: LR/heuristic fast path + HGB deep path; switch via env only with recorded tradeoff.
## Extrapolated replicas for N/s (gateway-bound, ~20/s per 4-worker replica — EXTRAPOLATION)
- 1k/s: ~50 replicas (or Flink path). 5k/s: ~250. 10k/s: ~500 or stream-native path.
These are extrapolations, not measurements — the honest conclusion is that the
per-event Python pipeline must move to the streaming path (Flink) for 10k/s.
## Per-component needs: stream workers ~1:4 gateway ratio (lighter work); prediction
co-located; PG single primary to ~5k decisions/s batched; Redis cluster past 50k lookups/s.
