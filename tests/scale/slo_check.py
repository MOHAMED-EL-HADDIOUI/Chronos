"""SLO validation: observed vs docs/SLO.md (spec 45/46). Reads latest scale reports."""
import glob, json
SLOS = {"error_rate": 0.001, "p95_ms": 250}
def main():
    files = sorted(glob.glob("reports/scale/compose-r*.json") + glob.glob("reports/scale/w*.json"))
    if not files: print("no scale reports yet"); return
    for f in files[-6:]:
        r = json.load(open(f))
        er, p95 = r.get("error_rate", 1), r.get("p95_ms", 1e9)
        print(f"{f}: error {er} (<= {SLOS['error_rate']}) p95 {p95}ms (<= {SLOS['p95_ms']}ms) ->",
              "PASS" if er <= SLOS["error_rate"] and p95 <= SLOS["p95_ms"] else "FAIL")
main()
