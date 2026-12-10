import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class RequestItemCreate(BaseModel):
    item_name: str = Field(min_length=2, max_length=200)
    category: str
    unit: str = "units"
    requested_quantity: float = Field(gt=0)


class RequestItemRead(BaseModel):
    id: uuid.UUID
    item_name: str
    category: str
    unit: str
    requested_quantity: float
    allocated_quantity: float
    delivered_quantity: float

    model_config = {"from_attributes": True}


class EmergencyRequestCreate(BaseModel):
    disaster_id: Optional[uuid.UUID] = None
    affected_location_id: Optional[uuid.UUID] = None
    category: str = "ESSENTIAL_SUPPLIES"
    location_name: str = Field(min_length=2, max_length=255)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    affected_population: int = Field(ge=0, default=0)
    priority: str = "MEDIUM"
    description: Optional[str] = None
    supporting_evidence: Optional[str] = None
    items: List[RequestItemCreate] = Field(min_length=1)


class EmergencyRequestStatusUpdate(BaseModel):
    status: str
    priority: Optional[str] = None
    note: Optional[str] = None


class EmergencyRequestRead(BaseModel):
    id: uuid.UUID
    request_code: str
    requester_name: str
    disaster_id: Optional[uuid.UUID]
    affected_location_id: Optional[uuid.UUID]
    category: str
    location_name: str
    latitude: float
    longitude: float
    affected_population: int
    priority: str
    description: Optional[str]
    status: str
    status_history: List[Dict[str, Any]]
    source_type: str
    simulation_id: Optional[uuid.UUID]
    created_at: datetime
    updated_at: datetime
    items: List[RequestItemRead] = []

    model_config = {"from_attributes": True}
