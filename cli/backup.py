"""chronos backup/restore/verify-backup (spec 37/38): sqlite+lake+registry+artifacts+policies."""
import argparse, json, os, shutil, time
ROOT = "."
PARTS = ["chronos.db", "lake", "ml/registry/registry.json", "ml/artifacts", "config/policies_v2.yaml", "config/sequences.yaml"]
def backup(dest=None):
    dest = dest or f"backups/{time.strftime('%Y%m%d-%H%M%S')}"
    os.makedirs(dest, exist_ok=True); manifest = {}
    for p in PARTS:
        s = os.path.join(ROOT, p)
        if os.path.exists(s):
            d = os.path.join(dest, p)
            if os.path.isdir(s): shutil.copytree(s, d, dirs_exist_ok=True)
            else: os.makedirs(os.path.dirname(d) or dest, exist_ok=True); shutil.copy2(s, d)
            manifest[p] = True
    json.dump({"at": time.time(), "parts": manifest}, open(os.path.join(dest, "manifest.json"), "w"), indent=2)
    print(f"backup -> {dest} ({len(manifest)} parts)")
def verify(dest):
    m = json.load(open(os.path.join(dest, "manifest.json")))
    ok = all(os.path.exists(os.path.join(dest, p)) for p in m["parts"])
    print({"backup": dest, "consistent": ok, "parts": list(m["parts"])})
def restore(dest):
    for p in json.load(open(os.path.join(dest, "manifest.json")))["parts"]:
        s = os.path.join(dest, p); d = os.path.join(ROOT, p)
        if os.path.isdir(s): shutil.copytree(s, d, dirs_exist_ok=True)
        else: shutil.copy2(s, d)
    print(f"restored {dest}")
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["backup", "restore", "verify"]); ap.add_argument("--dest", default=None)
    a = ap.parse_args()
    {"backup": lambda: backup(a.dest), "restore": lambda: restore(a.dest), "verify": lambda: verify(a.dest)}[a.cmd]()
