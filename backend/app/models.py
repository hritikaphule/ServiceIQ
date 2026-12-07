from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field

Status = Literal["OK", "WARNING", "FAULT"]


class TelemetryReading(BaseModel):
    """A single telemetry sample published by a machine over MQTT."""

    machine_id: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    temperature_c: float
    vibration_mm_s: float
    cycle_count: int
    status: Status = "OK"
