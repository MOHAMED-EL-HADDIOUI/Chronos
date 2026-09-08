"""Replay bronze lake files through the gateway (backfill / backtest / incident review)."""
import argparse, glob, json, httpx
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--date",default="*"); ap.add_argument("--url",default="http://localhost:8000"); ap.add_argument("--limit",type=int,default=1000)
    a=ap.parse_args(); files=sorted(glob.glob(f"lake/bronze/date={a.date}/**/*.json",recursive=True))[:a.limit]
    ok=0
    for f in files:
        ev=json.load(open(f)); ev.pop("features",None)
        try:
            httpx.post(f"{a.url}/api/v1/events",json={"event_type":ev.get("event_type","transaction"),"source":ev.get("source","replay"),
              "entity_id":ev.get("entity_id","x"),"payload":ev.get("payload",{})},headers={"X-API-Key":"chronos-dev-key"},timeout=10); ok+=1
        except Exception as e: print("fail",e)
    print(f"replayed {ok}/{len(files)}")
if __name__=="__main__": main()
