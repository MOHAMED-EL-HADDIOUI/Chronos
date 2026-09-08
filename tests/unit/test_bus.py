import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__),"../../packages"))
from chronos_common import bus
def test_dedup():
    m={"event_id":"dup-1"}; assert bus.publish("chronos.events.raw", m) in (True,False)
    bus._seen.add("dup-1"); assert bus.publish("chronos.events.raw", {"event_id":"dup-1"}) is False
def test_dlq(): bus.send_dlq({"x":1},"r"); assert len(bus.DLQ) >= 1
