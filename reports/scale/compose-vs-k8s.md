# Compose vs Kubernetes (honest status)

No superiority claim: no K8s load run has been executed (cluster exists,
KEDA CRD install + workload deploy pending). Compose production stack boots
and serves (measured). Comparison table will be filled after both runs:

| dimension | compose (measured) | k8s (pending) |
|---|---|---|
| throughput | ~13–38/s (3×4 workers, shared box) | — |
| latency p95 | ~2–6 s under flood | — |
| startup | ~2 min (model warm) | — |
| scaling | manual replicas | HPA + KEDA (manifests ready) |
| failure recovery | restart policy | PDB/anti-affinity (manifests ready) |
