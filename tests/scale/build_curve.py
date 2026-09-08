"""Build scale_curve.{csv,json,md} from measured reports (spec 11)."""
import csv
import glob
import json
import os
rows = []
for f in sorted(glob.glob("reports/scale/*.json")):
    if os.path.basename(f).startswith("scale_curve"):
        continue
    r = json.load(open(f))
    rows.append({"run": os.path.basename(f), "workers": r.get("workers"), "rate": r.get("rate"),
                 "input_rate": r.get("input_rate"), "actual_rate": r.get("actual_rate", r.get("throughput")),
                 "p50_ms": r.get("p50_ms", r.get("p50")), "p95_ms": r.get("p95_ms", r.get("p95")),
                 "p99_ms": r.get("p99_ms", r.get("p99")),
                 "error_rate": r.get("error_rate"), "seconds": r.get("seconds"),
                 "cpu_percent": r.get("cpu_percent"), "memory_mb": r.get("memory_mb")})
json.dump(rows, open("reports/scale/scale_curve.json", "w"), indent=2)
with open("reports/scale/scale_curve.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
lines = ["# Scale curve (measured)", "",
         "| run | workers/rate | input/s | actual/s | p50 | p95 | p99 | err |",
         "|---|---|---|---|---|---|---|---|"]
for r in rows:
    tag = r.get("workers") if r.get("workers") is not None else r.get("rate")
    lines.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (
        r["run"], tag, r["input_rate"], r["actual_rate"],
        r["p50_ms"], r["p95_ms"], r["p99_ms"], r["error_rate"]))
open("reports/scale/scale_curve.md", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
