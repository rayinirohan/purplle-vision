from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime
from enum import Enum

class EventType(str, Enum):
    person_entered = "person_entered"
    person_exited = "person_exited"
    zone_entered = "zone_entered"
    zone_exited = "zone_exited"
    dwell_time_exceeded = "dwell_time_exceeded"

class EventMetadata(BaseModel):
    zone_id: Optional[str] = None
    confidence: Optional[float] = None
    dwell_time_seconds: Optional[int] = None
    # Allow other dynamic metadata fields
    model_config = {
        "extra": "allow"
    }

class IntelligenceEvent(BaseModel):
    event_id: str = Field(..., description="Unique identifier for the event")
    timestamp: datetime = Field(..., description="ISO 8601 timestamp")
    camera_id: str = Field(..., description="Source camera ID")
    person_id: str = Field(..., description="Tracked person ID")
    event_type: EventType = Field(..., description="Type of event")
    metadata: EventMetadata = Field(default_factory=EventMetadata)
