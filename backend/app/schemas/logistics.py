import uuid
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class SupplierCreate(BaseModel):
    name: str
    organisation_type: str = "NGO"
    contact_person: str
    phone: str
    email: str
    address: str
    location_name: str
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    delivery_capability: str = "OWN_FLEET"


class SupplierOrderCreate(BaseModel):
    supplier_id: uuid.UUID
    item_id: uuid.UUID
    request_id: Optional[uuid.UUID] = None
    quantity: float = Field(gt=0)
    notes: Optional[str] = None


class VehicleCreate(BaseModel):
    registration_number: str
    vehicle_type: str = "MINI_TRUCK"
    capacity_units: float = Field(gt=0, default=500)
    current_location_name: str
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    driver_id: Optional[uuid.UUID] = None


class VehicleGPSUpdate(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    location_name: Optional[str] = None
    gps_source: str = "API_DEVICE"


class RouteRecommendRequest(BaseModel):
    origin_lat: float = Field(ge=-90, le=90)
    origin_lon: float = Field(ge=-180, le=180)
    origin_name: str = "Origin"
    destination_lat: float = Field(ge=-90, le=90)
    destination_lon: float = Field(ge=-180, le=180)
    destination_name: str = "Destination"
    vehicle_type: str = "MINI_TRUCK"


class DeliveryCreate(BaseModel):
    request_id: uuid.UUID
    warehouse_id: Optional[uuid.UUID] = None
    vehicle_id: Optional[uuid.UUID] = None
    destination_name: str
    destination_lat: float
    destination_lon: float
    items: List[Dict[str, Any]] = []


class DeliveryStatusUpdate(BaseModel):
    status: str
    progress_pct: Optional[float] = Field(default=None, ge=0, le=100)
    note: Optional[str] = None
