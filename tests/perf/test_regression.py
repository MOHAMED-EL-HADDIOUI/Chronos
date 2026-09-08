"""Performance regression guard (spec 50): tolerances generous to avoid env flakes."""
import sys, time
sys.path.insert(0, "ml"); sys.path.insert(0, "packages")
import numpy as np
from inference.base import ModelLoader
def test_inference_no_regression():
    m = ModelLoader.load("fraud-hgb"); m.predict_proba(np.zeros((1, 8)))
    t = time.time()
    for _ in range(50): m.predict_proba(np.zeros((1, 8)))
    per = (time.time() - t) / 50 * 1000
    assert per < 50, f"inference regressed: {per:.1f}ms/ev"  # baseline ~2-5ms; 10x headroom
def test_feature_lookup_no_regression():
    import asyncio
    from chronos_common.store import set_feature, get_feature
    async def go():
        await set_feature("rg", {"v": 1})
        t = time.time()
        for _ in range(200): await get_feature("rg")
        return (time.time() - t) / 200 * 1000
    assert asyncio.run(go()) < 5, "feature lookup regressed"
