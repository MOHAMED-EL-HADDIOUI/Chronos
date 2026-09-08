"""Container entrypoint: single worker (serve path) or multi-worker via uvicorn import string."""
import os
workers = int(os.getenv("WORKERS", "1"))
if workers >= 2:
    import sys
    sys.path.insert(0, "/app")
    os.execvp("python", ["python", "-m", "uvicorn", "shim_app:app",
                         "--host", "0.0.0.0", "--port", os.getenv("PORT", "8000"),
                         "--workers", str(workers),
                         "--log-level", os.getenv("LOG_LEVEL", "info")])
else:
    import importlib.util
    import uvicorn
    svc = os.getenv("SERVICE", "apps.api-gateway.app").removesuffix(".py")
    path = f"/app/{svc.replace('.', '/')}.py" if "/" not in svc else f"/app/{svc}.py"
    spec = importlib.util.spec_from_file_location("svc", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    uvicorn.run(mod.app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")),
                log_level=os.getenv("LOG_LEVEL", "info"))
