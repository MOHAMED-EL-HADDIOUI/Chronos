import logging, sys, uuid
def get_logger(name: str):
    l = logging.getLogger(name)
    if not l.handlers:
        h = logging.StreamHandler(sys.stdout)
        h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s [%(name)s] %(message)s"))
        l.addHandler(h); l.setLevel(logging.INFO)
    return l
def new_trace() -> str: return uuid.uuid4().hex[:16]
