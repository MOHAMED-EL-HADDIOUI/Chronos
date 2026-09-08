import importlib.util
def test_drift():
    s=importlib.util.spec_from_file_location("d","ml/monitoring/drift.py"); m=importlib.util.module_from_spec(s); s.loader.exec_module(m)
    assert m.check({})["alert"] is False
