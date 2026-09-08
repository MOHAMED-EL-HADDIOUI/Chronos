"""Prometheus client metrics (spec 28). /metrics exposes text; JSON API untouched."""
from prometheus_client import Counter, Histogram, Gauge, CONTENT_TYPE_LATEST, generate_latest
EV_IN = Counter("events_ingested_total","ingested"); EV_OK = Counter("events_processed_total","processed")
EV_FAIL = Counter("events_failed_total","failed")
KAFKA_LAG = Gauge("kafka_consumer_lag","lag",["topic"])
STREAM_LAT = Histogram("stream_processing_latency","s",buckets=(.005,.01,.025,.05,.1,.25,.5,1))
FEAT_LAT = Histogram("feature_lookup_latency","s",buckets=(.001,.005,.01,.05,.1))
MODEL_LAT = Histogram("model_inference_latency","s",buckets=(.005,.01,.025,.05,.1,.25)); MODEL_ERR = Counter("model_errors","e")
LLM_LAT = Histogram("llm_latency","s",buckets=(.05,.2,.5,1,2,8)); LLM_TOK = Counter("llm_tokens","t",["dir"]); LLM_FB = Counter("llm_fallbacks","f")
DEC_LAT = Histogram("decision_latency","s",buckets=(.005,.01,.05,.1)); DEC_ERR = Counter("decision_errors","e")
ACT_OK = Counter("action_success_total","ok",["type"]); ACT_FAIL = Counter("action_failure_total","fail",["type"])
def exposition(): return generate_latest(), CONTENT_TYPE_LATEST
