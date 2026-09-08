"""Immutable audit v2: actor/tenant/timestamp/operation/resource/before/after/trace_id."""
import time
from . import bus
def record(actor, tenant, operation, resource, before=None, after=None, trace_id="-"):
    e = {"actor":actor,"tenant":tenant,"timestamp":time.time(),"operation":operation,
         "resource":resource,"before":before or {},"after":after or {},"trace_id":trace_id}
    bus.audit(e); bus.publish("chronos.audit", {"audit_id":trace_id,**e}); return e
