"""Canonical contracts v2 (additive over v1): versioning, fingerprints, producer/consumer validation."""
from __future__ import annotations
import hashlib, json
from datetime import datetime, timezone
from pydantic import Field
from .events import ChronosEvent
class ChronosEventV2(ChronosEvent):
    event_version: int = 1
    ingested_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    correlation_id: str = ""
    partition_key: str = ""
    def __init__(self, **d):
        super().__init__(**d)
        if not self.partition_key: self.partition_key = self.key()
        if not self.correlation_id: self.correlation_id = self.trace_id
def fingerprint(schema: dict) -> str:
    return hashlib.sha256(json.dumps(schema, sort_keys=True).encode()).hexdigest()[:16]
def validate_producer(ev: dict) -> ChronosEventV2: return ChronosEventV2(**ev)
def validate_consumer(ev: dict) -> ChronosEventV2:
    e = ChronosEventV2(**ev)  # same contract both sides; version gate below
    if e.event_version > 2: raise ValueError("unsupported event_version")
    return e
