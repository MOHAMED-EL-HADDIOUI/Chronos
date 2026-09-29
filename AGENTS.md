# AGENTS.md — CHRONOS

## Setup
- Python 3.12 (CI uses 3.12; `requires-python >=3.11`). `pip install -r requirements.txt`
- `cp .env.example .env` — defaults run with zero infra: SQLite (`chronos.db`), in-memory bus, deterministic LLM fallback, `API_KEY=chronos-dev-key`, tenant `tenant-001`
- Real infra is opt-in via env: `KAFKA_BROKERS` → Kafka mirror, `DATABASE_URL` → Postgres, `REDIS_URL` → Redis, `LLM_API_KEY` → real LLM. All additive; empty = local fallback
- Frontend: `cd apps/frontend && npm install && npm run dev` (:3000). Gateway CORS allows only `http://localhost:3000`

## Commands (`Makefile` is truth)
- `pytest -q` — full suite (~48 tests). Focused: `pytest -q tests/integration tests/e2e`
- `ruff check packages services apps ml data cli tests` — config selects only `E9,F` (`pyproject.toml`); keep it that narrow
- `python -m mypy packages/chronos_common --ignore-missing-imports` — only that package is typechecked
- `python tests/security/scan.py` — secret-scan CI gate, must exit 0 (no `sk-*`, `AKIA*`, private keys in `.py`/`.yml`)
- CI order (`ci.yml`): ruff → mypy (both `|| true`) → `pytest -q` → security scan → `npm ci && npm run build` in `apps/frontend`
- `make dev` starts infra subset (postgres/redis/redpanda/minio/opensearch/prometheus/grafana) + gateway directly; full stack is `docker compose -f docker-compose.production.yml up -d` (gateways :8000/8010/8011, workers ×2, Redpanda, Postgres, Redis, Flink, Prometheus, Grafana, OTel)
- Train/eval: `python ml/training/train_v2.py --samples 12000`; `python ml/evaluation/backtest.py --n 5000`
- Demo/smoke (needs gateway on :8000): `python cli/chronos.py demo --events 200`; `python tests/chaos/run.py`; scale: `python tests/scale/compose_run.py --rate 100 --duration 60s`

## Architecture (non-obvious)
- `apps/api-gateway/app.py` is the orchestrator AND the whole E2E pipeline (`POST /api/v1/events` → validate → features → ML → reasoning → policy → audit → lake). The `services/*` (:8001–:8009) exist but the gateway duplicates the pipeline inline — edit the gateway for E2E changes
- Shared logic lives in `packages/chronos_common/` (`bus`, `contracts`, `policy_v2`, `auth`, `tenancy`, ...). Import as `from chronos_common import X`; every service does `sys.path.insert(.../packages)` first — preserve that hack in new entrypoints
- **LLM reasons, policy decides**: `policy_v2.evaluate()` runs after LLM output, deterministically. Never let LLM output bypass policy. `config/policies_v2.yaml` (all/any nesting, tenant scope) is the live file; `config/policies.yaml` legacy shape still loads — keep both evaluating
- Bus (`bus.py`) is at-least-once + dedup via `_seen` set. Never claim exactly-once. Kafka mirroring happens only when `KAFKA_BROKERS` is set, via one shared producer
- Auth has two paths (`tenancy.py`/`security.py`): `X-API-Key: chronos-dev-key` (+ optional `X-Tenant`) or `Authorization: Bearer <JWT>`. Tests/CLI use `X-API-Key`. Tenant isolation is `tenancy.scope()` filtering on `tenant_id` — apply it to every new list endpoint
- DLQ retry/discard (`POST /api/v1/dlq/{rid}/retry|discard`) requires `incident:manage` role (OPERATOR has it, VIEWER does not)
- ML: `ml/inference/base.py` `ModelRouter` — primary `fraud-hgb`, shadow `fraud-lr`, canary `fraud-rf`. Override via `MODEL_PRIMARY` / `CANARY_PCT` env. Pinned `scikit-learn==1.5.2 numpy==1.26.4 scipy==1.13.1` — do not bump casually
- Events use `contracts.ChronosEventV2` (additive over v1: `event_version`, `ingested_at`, `correlation_id`, `partition_key`). v1 payloads must keep validating; only add endpoints/fields, never rename REST paths

## Gotchas
- `CURRENT_STATE.md` / `CURRENT_ARCHITECTURE.md` are dated snapshots (e.g. "21/21 tests", "JWT absent") — trust `README.md`, `Makefile`, `ci.yml`, and code over them. `VERIFICATION_REPORT_V3.md` is the evidence source; its honest FAIL (1k/s not reached, knee ~100–150/s GIL-bound) must not be rewritten as success
- Load/chaos/scale tests and `cli/chronos.py demo|benchmark` require a running gateway — they are not hermetic unit tests
- `bus._seen`/`_store` are process-local: multi-replica dedup/replay only works via Kafka + Postgres (production compose), not `docker-compose.yml` singletons
