def test_train_smoke():
    import subprocess, sys
    r = subprocess.run([sys.executable,"ml/training/train.py","--samples","2000"],capture_output=True,text=True,cwd=".")
    assert r.returncode==0, r.stderr[-2000:]
