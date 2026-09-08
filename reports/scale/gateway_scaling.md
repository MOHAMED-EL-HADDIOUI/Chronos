# Gateway scaling (measured, local processes)

| workers | throughput/s | p50 | p95 | errors |
|---|---|---|---|---|
| 1 | 6.9 | n/a (old harness) | n/a | 0 |
| 2 | 7.7 | n/a (old harness) | n/a | 0 |
| 4 | 12.8 | 1409 | 2634 | 0 |

efficiency(4) = 12.8 / (4 × 6.9) = 0.46 — sub-linear: GIL-bound Python stages +
shared-box contention. Scaling unit validated (more processes = more throughput),
but per-process ceiling (~3–7/s with full ML/policy/lake/audit path) means 1k/s
needs the streaming-native path or ~150 replicas — see docs/CAPACITY_MODEL.md.
Not linear — measured, not assumed.
