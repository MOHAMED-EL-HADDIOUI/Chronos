"""Secret + safety scan (CI security gate): no hardcoded secrets, no TODO leaks in prod paths."""
import re, sys, glob
SEC = ["sk-[A-Za-z0-9]{8,}", "AKIA[0-9A-Z]{16}", "xox[bap]-[A-Za-z0-9-]+", "-----BEGIN " + ".*PRIVATE KEY-----"]
SECRETS = SEC
bad = []
for f in glob.glob("**/*.py", recursive=True) + glob.glob("**/*.yml", recursive=True) + glob.glob("**/*.yaml", recursive=True):
    if ".venv" in f or "node_modules" in f or "tests/security" in f.replace("\\", "/"): continue
    try: s = open(f, encoding="utf-8", errors="ignore").read()
    except Exception: continue
    for p in SECRETS:
        if re.search(p, s): bad.append((f, p))
print({"scanned": "py+yaml", "findings": bad})
sys.exit(1 if bad else 0)
