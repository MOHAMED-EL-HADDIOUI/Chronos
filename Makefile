PY=python
.PHONY: dev test integration-test lint typecheck security simulate benchmark backtest replay build clean install train demo
install:
	pip install -r requirements.txt
dev:
	docker compose up -d postgres redis redpanda minio opensearch prometheus grafana || true
	$(PY) apps/api-gateway/app.py
test:
	pytest -q
integration-test:
	pytest -q tests/integration tests/e2e
lint:
	ruff check packages services apps ml data cli tests 2>&1 | head -50
typecheck:
	python -m mypy packages/chronos_common --ignore-missing-imports 2>&1 | tail -20 || true
security:
	python tests/security/scan.py
simulate:
	$(PY) data/generators/simulator_v2.py --domain fraud --rate 200 --duration 1m
benchmark:
	$(PY) tests/load/bench.py 2000
backtest:
	$(PY) ml/evaluation/backtest.py --n 5000
replay:
	$(PY) cli/chronos.py replay
production-smoke-test:
	$(PY) cli/chronos.py demo --events 200
	$(PY) tests/chaos/run.py
scale-test:
	$(PY) tests/scale/scale_test.py --workers 2 --total 1000 --conc 20
build:
	docker compose build
train:
	$(PY) ml/training/train_v2.py --samples 12000
demo:
	$(PY) cli/chronos.py demo --events 200
clean:
	rm -rf __pycache__ .pytest_cache chronos.db ml/artifacts/*.joblib
