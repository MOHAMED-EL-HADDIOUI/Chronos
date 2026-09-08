"""Retry docker compose build/up until the flaky daemon cooperates."""
import subprocess
import sys
import time
def run(*args):
    return subprocess.run(["docker", "compose", "-f", "docker-compose.production.yml", *args],
                          capture_output=True, text=True, timeout=1200)
for attempt in range(1, 11):
    print(f"attempt {attempt}: build", flush=True)
    b = run("build", "gateway-1", "gateway-2", "gateway-3")
    if b.returncode == 0:
        print("build OK", flush=True)
        break
    print("build failed, waiting 60s", flush=True)
    time.sleep(60)
else:
    sys.exit("build failed 10x")
for attempt in range(1, 11):
    print(f"attempt {attempt}: up", flush=True)
    u = run("up", "-d", "gateway-1", "gateway-2", "gateway-3")
    if u.returncode == 0:
        print("up OK", flush=True)
        break
    time.sleep(60)
else:
    sys.exit("up failed 10x")
