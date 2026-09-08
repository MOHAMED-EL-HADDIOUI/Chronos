"""Canonical event schema (spec section 6), versioned v1/v2."""
from __future__ import annotations
import uuid
from datetime import datetime, timezone
from typing import Any, Optional
from pydantic import BaseModel, Field, field_validator
class Location(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
class EventMeta(BaseModel):
    ip: str = "masked"; device: str = "unknown"
class ChronosEvent(BaseModel):
    schema_version: str = "v1"
    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    event_type: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    source: str
    source_version: str = "1.0"
    entity_id: str
    tenant_id: str = "tenant-001"
    trace_id: str = Field(default_factory=lambda: uuid.uuid4().hex[:16])
    location: Optional[Location] = None
    payload: dict[str, Any] = Field(default_factory=dict)
    metadata: EventMeta = Field(default_factory=EventMeta)
    @field_validator("event_type")
    @classmethod
    def _t(cls, v):
        allowed = {"transaction","login","sensor","traffic","api_log","gps","business","telemetry","firewall"}
        if v not in allowed: raise ValueError(f"unknown event_type {v}")
        return v
    def key(self) -> str:
        return str(self.payload.get("account_id") or self.payload.get("device_id")
                   or self.payload.get("user_id") or self.payload.get("sensor_id") or self.entity_id)
COMPAT = {"v1": ["v1","v2"], "v2": ["v2"]}
def check_compat(ver: str):
    if ver not in COMPAT: raise ValueError(f"unsupported schema {ver}")
