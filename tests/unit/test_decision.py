OPS={">=":lambda a,b:a>=b,">":lambda a,b:a>b};
def test_policy():
    feats={"fraud_probability":0.95}
    assert OPS[">="](feats["fraud_probability"],0.90)
