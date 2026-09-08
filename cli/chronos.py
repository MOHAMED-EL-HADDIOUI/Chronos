"""chronos CLI: init/run/events/simulate/pipeline/models/incidents/replay/benchmark (spec 49/50)."""
import typer, json, time
app = typer.Typer()
@app.command()
def init(): typer.echo("chronos initialized. copy .env.example -> .env")
@app.command()
def demo(events: int = 200, rate: int = 50):
    import httpx
    sent=0
    for i in range(events):
        fraud = i % 20 == 19
        httpx.post("http://localhost:8000/api/v1/events",
          json={"event_type":"transaction","source":"payments","entity_id":"acc-123",
                "payload":{"amount":9500 if fraud else 120,"currency":"MAD","new_device":fraud,"new_country":fraud}},
          headers={"X-API-Key":"chronos-dev-key"}, timeout=10); sent+=1
    typer.echo(f"demo done: {sent} events (every 20th fraudulent)")
@app.command()
def simulate(events: int = 5000, rate: int = 500):
    import subprocess, sys; subprocess.run([sys.executable,"data/generators/simulator.py","--events",str(events),"--rate",str(rate)])
@app.command()
def replay(topic: str = "chronos.events.raw", speed: float = 10.0):
    import sys; sys.path.insert(0,"packages")
    from chronos_common.bus import replay as r
    typer.echo(json.dumps({"topic":topic,"stored":len(r(topic)),"speed":f"{speed}x"}, indent=2))
@app.command()
def backfill(source: str = "bronze", date: str = "*", limit: int = 1000):
    import subprocess, sys; subprocess.run([sys.executable,"data/pipelines/replay_lake.py","--date",date,"--limit",str(limit)])
@app.command()
def reprocess(topic: str = "chronos.events.raw", speed: float = 10.0):
    import sys; sys.path.insert(0,"packages")
    from chronos_common.bus import replay as r
    typer.echo(f"reprocess {len(r(topic))} msgs from {topic} at {speed}x")
@app.command()
def re_infer(model: str = "fraud-hgb", limit: int = 500):
    import subprocess, sys; subprocess.run([sys.executable,"ml/evaluation/backtest.py","--a",model,"--n",str(limit)])
@app.command()
def backtest(model: str = "fraud-hgb", n: int = 5000):
    import subprocess, sys; subprocess.run([sys.executable,"ml/evaluation/backtest.py","--a",model,"--n",str(n)])
@app.command()
def benchmark(events: int = 10000):
    import httpx
    t0=time.time()
    for i in range(events):
        httpx.post("http://localhost:8000/api/v1/events", json={"event_type":"telemetry","source":"bench","entity_id":"b-1","payload":{}}, headers={"X-API-Key":"chronos-dev-key"}, timeout=10)
    dt=time.time()-t0; typer.echo(f"{events} events in {dt:.1f}s = {events/dt:.0f}/s")
@app.command()
def retrain(samples: int = 8000):
    import subprocess, sys; subprocess.run([sys.executable,"ml/retraining/pipeline.py"])
@app.command()
def train(dataset: str = "fraud-v5", model: str = "hgb", samples: int = 12000):
    import subprocess, sys
    typer.echo(f"dataset={dataset} model={model}")
    subprocess.run([sys.executable,"ml/training/train_v2.py","--samples",str(samples)])
@app.command()
def scale_test(workers: int = 1, total: int = 1000, conc: int = 20):
    import subprocess, sys; subprocess.run([sys.executable,"tests/scale/scale_test.py","--workers",str(workers),"--total",str(total),"--conc",str(conc)])
@app.command()
def backup(cmd: str = "backup", dest: str = ""):
    import subprocess, sys; subprocess.run([sys.executable,"cli/backup.py",cmd]+(["--dest",dest] if dest else []))
@app.command()
def migrate():
    import sys; sys.path.insert(0,"packages")
    from chronos_common.migrations import migrate as m; typer.echo(str(m()))
@app.command()
def pipeline(): typer.echo("SOURCE->INGEST->KAFKA->STREAM->FEATURES->ML->LLM->DECISION->ACTION (see docs/ARCHITECTURE.md)")
@app.command()
def models():
    try: typer.echo(open("ml/registry/registry.json").read())
    except Exception: typer.echo('{"models":[]}')
@app.command()
def incidents(): typer.echo("GET http://localhost:8006/api/v1/incidents (X-API-Key header)")
@app.command()
def events(): typer.echo("GET http://localhost:8000/api/v1/events (X-API-Key header)")
if __name__=="__main__": app()
