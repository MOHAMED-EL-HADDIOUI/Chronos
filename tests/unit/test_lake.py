import sys,os,glob; sys.path.insert(0, os.path.join(os.path.dirname(__file__),"../../packages"))
os.environ["LAKE_PATH"]="./lake_test"
from chronos_common.lake import write
def test_lake():
    write("bronze",{"event_id":"t1","event_type":"transaction","tenant_id":"tenant-001"})
    assert glob.glob("./lake_test/bronze/**",recursive=True)
