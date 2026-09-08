import sys,os; sys.path.insert(0, os.path.join(os.path.dirname(__file__),"../../packages"))
from chronos_common.rag import retrieve
def test_rag(): assert any("policy" in r["id"] for r in retrieve("fraud probability human review"))
