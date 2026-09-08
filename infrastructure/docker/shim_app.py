"""Uvicorn import-string shim for multi-worker containers (spec: replicas are the scaling unit)."""
import os
import sys
sys.path.insert(0, "/app")
sys.path.insert(0, "/app/packages")
sys.path.insert(0, "/app/ml")
import importlib.util
svc = os.getenv("SERVICE", "apps.api-gateway.app").removesuffix(".py")
path = f"/app/{svc.replace('.', '/')}.py" if "/" not in svc else f"/app/{svc}.py"
spec = importlib.util.spec_from_file_location("svcapp", path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
app = mod.app
