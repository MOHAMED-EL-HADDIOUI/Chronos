"""ML micro-batch coalescer (sync-safe): concurrent submit() calls share one batched inference (spec 23/57)."""
import os
import queue
import threading
import time
FLUSH_MS = int(os.getenv("ML_BATCH_MS", "8"))
MAX_BATCH = int(os.getenv("ML_BATCH_MAX", "64"))
_Q: queue.Queue = queue.Queue()
_lat: list = []
_thread = None
def _run(model_fn):
    import numpy as _np
    buf = []
    while True:
        try:
            item = _Q.get(timeout=FLUSH_MS / 1000)
            buf.append(item)
            while len(buf) < MAX_BATCH:
                try:
                    buf.append(_Q.get_nowait())
                except queue.Empty:
                    break
            t = time.time()
            try:
                probs = model_fn(_np.array([x for _, x in buf]))[:, 1]
                for (fut, _), p in zip(buf, probs):
                    if not fut.done():
                        fut.set_result(float(p))
            except Exception as e:
                for fut, _ in buf:
                    if not fut.done():
                        fut.set_exception(e)
            _lat.append((time.time() - t) * 1000)
            del _lat[:-200]
            buf = []
        except queue.Empty:
            continue
def start(model_fn):
    global _thread
    if _thread is None:
        _thread = threading.Thread(target=_run, args=(model_fn,), daemon=True)
        _thread.start()
def submit(x, timeout=15.0):
    import concurrent.futures as _cf
    fut = _cf.Future()
    _Q.put((fut, x))
    return fut.result(timeout=timeout)
def stats():
    s = sorted(_lat)
    return {"batches": len(s), "p50_ms": round(s[len(s)//2], 2) if s else 0}
