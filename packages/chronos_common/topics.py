"""Kafka topic catalogue (spec section 7)."""
TOPICS = [
 "chronos.events.raw","chronos.events.validated","chronos.events.enriched",
 "chronos.features","chronos.predictions","chronos.anomalies","chronos.alerts",
 "chronos.decisions","chronos.actions","chronos.feedback","chronos.audit","chronos.dlq",
]
PARTITIONS = 6
RETENTION_MS = 7*24*3600*1000
