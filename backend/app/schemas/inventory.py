import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class WarehouseCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    address: str
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    contact_person: str
    contact_phone: str
    contact_email: Optional[str] = None
    storage_capacity_units: float = Field(gt=0, default=10000)


class WarehouseUpdate(BaseModel):
    name: Optional[str] = None
    address: Optional[str] = None
    contact_person: Optional[str] = None
    contact_phone: Optional[str] = None
    operating_status: Optional[str] = None
    storage_capacity_units: Optional[float] = Field(default=None, gt=0)


class WarehouseRead(BaseModel):
    id: uuid.UUID
    name: str
    address: str
    latitude: float
    longitude: float
    contact_person: str
    contact_phone: str
    contact_email: Optional[str]
    storage_capacity_units: float
    operating_status: str
    source_type: str
    total_available_units: float = 0.0
    total_reserved_units: float = 0.0
    utilisation_pct: float = 0.0

    model_config = {"from_attributes": True}


class InventoryTransactionCreate(BaseModel):
    warehouse_id: uuid.UUID
    item_id: uuid.UUID
    transaction_type: str  # ADD | REMOVE | RESERVE | RELEASE | ADJUST | TRANSFER
    quantity: float = Field(gt=0)
    target_warehouse_id: Optional[uuid.UUID] = None
    notes: Optional[str] = None


class InventoryRecordRead(BaseModel):
    id: uuid.UUID
    warehouse_id: uuid.UUID
    warehouse_name: str
    item_id: uuid.UUID
    sku: str
    item_name: str
    category: str
    unit: str
    available_quantity: float
    reserved_quantity: float
    damaged_quantity: float
    reorder_threshold: float
    is_low_stock: bool
    expiry_date: Optional[datetime]
    source_type: str
    updated_at: datetime


class InventoryTransactionRead(BaseModel):
    id: uuid.UUID
    warehouse_id: uuid.UUID
    item_id: uuid.UUID
    transaction_type: str
    quantity: float
    previous_available: float
    new_available: float
    notes: Optional[str]
    source_type: str
    created_at: datetime

    model_config = {"from_attributes": True}
