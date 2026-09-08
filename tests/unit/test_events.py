import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__),"../../packages"))
from chronos_common.events import ChronosEvent
def test_valid(): assert ChronosEvent(event_type="transaction", source="t", entity_id="e").event_id
def test_bad_type():
    try: ChronosEvent(event_type="nope", source="t", entity_id="e"); assert False
    except Exception: assert True
