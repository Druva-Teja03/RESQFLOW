import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class AffectedLocationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    location_type: str = "VILLAGE"
    district: Optional[str] = None
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    estimated_population: int = Field(ge=0, default=0)
    severity: str = "MODERATE"
    accessibility_status: str = "ACCESSIBLE"


class AffectedLocationRead(BaseModel):
    id: uuid.UUID
    disaster_id: uuid.UUID
    name: str
    location_type: str
    district: Optional[str]
    latitude: float
    longitude: float
    estimated_population: int
    severity: str
    accessibility_status: str
    source_type: str
    simulation_id: Optional[uuid.UUID]

    model_config = {"from_attributes": True}


class DisasterCreate(BaseModel):
    name: str = Field(min_length=3, max_length=255)
    category: str
    description: Optional[str] = None
    location_name: str = Field(min_length=2, max_length=255)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    severity: str = "MODERATE"
    affected_radius_km: float = Field(gt=0, le=1000, default=15.0)
    estimated_affected_population: int = Field(ge=0, default=0)
    data_source: str = "OPERATOR_REPORT"
    source_classification: str = "MANUAL_ENTRY"


class DisasterUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    severity: Optional[str] = None
    affected_radius_km: Optional[float] = Field(default=None, gt=0)
    estimated_affected_population: Optional[int] = Field(default=None, ge=0)
    status: Optional[str] = None


class DisasterRead(BaseModel):
    id: uuid.UUID
    code: str
    name: str
    category: str
    description: Optional[str]
    location_name: str
    latitude: float
    longitude: float
    severity: str
    affected_radius_km: float
    estimated_affected_population: int
    started_at: datetime
    resolved_at: Optional[datetime]
    data_source: str
    source_classification: str
    status: str
    source_type: str
    simulation_id: Optional[uuid.UUID]
    created_at: datetime
    updated_at: datetime
    affected_locations: List[AffectedLocationRead] = []

    model_config = {"from_attributes": True}
