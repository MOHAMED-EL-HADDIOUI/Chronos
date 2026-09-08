"""DLQ records with ids + retry/discard (spec 33)."""
import uuid, time
from . import bus
def push(service, topic, event, code, message, trace_id="-", retry_count=0):
    rec = {"id":uuid.uuid4().hex[:12],"original":event,"error_code":code,"error_message":message,
      "service":service,"timestamp":time.time(),"topic":topic,"partition":0,"offset":-1,
      "trace_id":trace_id,"retry_count":retry_count}
    bus.DLQ.append(rec); bus.METRICS["dlq"]+=1; return rec
def retry(rec_id):
    for r in list(bus.DLQ):
        if r.get("id")==rec_id:
            bus.publish("chronos.events.raw", r["original"]); bus.DLQ.remove(r); return {"retried":rec_id}
    return {"error":"not found"}
def discard(rec_id):
    for r in list(bus.DLQ):
        if r.get("id")==rec_id: bus.DLQ.remove(r); return {"discarded":rec_id}
    return {"error":"not found"}
