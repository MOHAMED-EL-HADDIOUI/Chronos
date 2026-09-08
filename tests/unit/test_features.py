import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__),"../../packages"))
from chronos_common.feature_engine import ingest, compute
def test_velocity():
    ingest("u1", {"event_type":"transaction","payload":{"amount":100},"entity_id":"u1"})
    ingest("u1", {"event_type":"transaction","payload":{"amount":120},"entity_id":"u1"})
    assert compute("u1")["transaction_velocity_5m"] >= 2
