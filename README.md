<div align="center">
  <img src="assets/logo.svg" alt="CHRONOS logo" width="180"/>
  <h1>CHRONOS</h1>
  <p><strong>Real-Time AI Decision Intelligence Platform</strong></p>
  <p>
    <img src="https://img.shields.io/badge/tests-48_passed-brightgreen" alt="tests"/>
    <img src="https://img.shields.io/badge/python-3.12-blue" alt="python"/>
    <img src="https://img.shields.io/badge/kafka-redpanda-red" alt="kafka"/>
    <img src="https://img.shields.io/badge/frontend-next.js_14-black" alt="frontend"/>
    <img src="https://img.shields.io/badge/license-MIT-lightgrey" alt="license"/>
  </p>
  <p><em>Streaming · Event Intelligence · Feature Engineering · ML Inference · Anomaly Detection · Temporal Correlation · RAG · LLM Reasoning · Policy Engine · Decision Automation · MLOps · Observability · Cloud Infrastructure</em></p>
</div>

---

## What it does

Every real-time event flows through one coherent intelligence lifecycle:

```text
EVENT → STREAM → FEATURES → MODEL → EVIDENCE → REASONING → POLICY → DECISION → ACTION → OUTCOME → LEARNING
```

Chronos answers, per event: *what happened? is it normal? what happens next? why? what should we do — automatically or with human approval? — and did it work?* Generic across fraud, IoT, cybersecurity, smart-city, logistics.

## Measured results (not claims)

Full evidence in [`VERIFICATION_REPORT_V3.md`](VERIFICATION_REPORT_V3.md). Highlights:

| Benchmark | Result |
|---|---|
| Test suite | **48/48 green** (unit + integration + E2E + chaos) |
| ML (fraud HGB 4.1.0) | F1 **0.965**, ROC-AUC 0.999, backtest net **+$316k** vs +$239k (LR) |
| Inference | p50 **2.1 ms**, micro-batch **0.095 ms/ev** (22x) |
| Kafka/Redpanda | produce **28.5k/s**, consume **27k/s** |
| Distributed fast path | **97/s @ 100/s offered**, p50 72 ms, 0 errors, PG-persisted |
| Saturation knee | ~100–150/s on 8-CPU shared box (GIL-bound; documented honestly) |
| Lint / types / secrets | Ruff + mypy clean, secret scan empty |

> 1k/s was **not** reached on available hardware — the report says FAIL with numbers, not marketing. The capacity model shows exactly what it takes.

## Quickstart

```bash
pip install -r requirements.txt
python ml/training/train_v2.py --samples 12000
python apps/api-gateway/app.py          # :8000
python cli/chronos.py demo --events 200 # fraud scenario -> REVIEW -> incident
cd apps/frontend && npm install && npm run dev   # :3000 command center
```

Full stack: `docker compose -f docker-compose.production.yml up -d` (3 gateways, stream/ML workers, Redpanda, Postgres, Redis, Flink, Prometheus, Grafana).

```bash
pytest -q                                   # full suite
python tests/scale/compose_run.py --rate 100 --duration 60s   # distributed scale
python ml/evaluation/backtest.py --n 5000   # model comparison + $ impact
python cli/backup.py backup                 # backup / restore / verify
```

## Architecture

9 FastAPI microservices (gateway orchestrator, event-gateway, stream-processor, feature/prediction/reasoning/decision/incident/notification) + schema registry, Next.js 20-route command center (live stream, forensic event timeline, graph explorer, model/policy/feature/incident/security UIs), Kafka topics ×12, Flink job, Redis online features, lake bronze/silver/gold, MLflow registry, Prometheus/Grafana/OTel, K8s + KEDA + Helm + Terraform/AWS.

Key design choices: **LLM reasons, policy decides** (LLM can never bypass policy); fast/deep dual path; at-least-once + idempotency (no false exactly-once claims); tenant isolation tested; every decision version-stamped and audited.

## Docs

- [`VERIFICATION_REPORT_V3.md`](VERIFICATION_REPORT_V3.md) — final scale validation with real outputs
- [`VERIFICATION_REPORT.md`](VERIFICATION_REPORT.md) / [`VERIFICATION_REPORT_V2.md`](VERIFICATION_REPORT_V2.md) — earlier phases
- [`docs/`](docs/) — architecture, ADRs (×10), runbooks, SLOs, RPO/RTO, delivery semantics, PII classification
- [`reports/scale/`](reports/scale/) — raw benchmark JSONs + saturation curve

## Author

**Mohamed El Haddioui** — Data / ML / AI Engineer

[![LinkedIn](https://img.shields.io/badge/LinkedIn-Connect-blue?logo=linkedin)](https://www.linkedin.com/in/mohamed-el-haddioui-ba8ba8170/) · 📧 [mohamedelhaddioui99@gmail.com](mailto:mohamedelhaddioui99@gmail.com) · 🌐 [mohamedelhaddioui.netlify.app](https://mohamedelhaddioui.netlify.app/)
