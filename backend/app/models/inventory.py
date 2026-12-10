import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, GeoPoint, SourceTrackingMixin, TimestampMixin


class Warehouse(Base, TimestampMixin, SourceTrackingMixin):
    __tablename__ = "warehouses"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(200), nullable=False, unique=True)
    address: Mapped[str] = mapped_column(Text, nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    geom: Mapped[Optional[str]] = mapped_column(GeoPoint(), nullable=True)
    contact_person: Mapped[str] = mapped_column(String(200), nullable=False)
    contact_phone: Mapped[str] = mapped_column(String(50), nullable=False)
    contact_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    storage_capacity_units: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False, default=10000)
    operating_status: Mapped[str] = mapped_column(String(32), nullable=False, default="OPERATIONAL")
    organisation_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("organisations.id", ondelete="SET NULL"), nullable=True
    )
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    inventory_records: Mapped[list["WarehouseInventory"]] = relationship(
        "WarehouseInventory", back_populates="warehouse", cascade="all, delete-orphan"
    )


class InventoryItem(Base, TimestampMixin):
    __tablename__ = "inventory_items"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sku: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    unit: Mapped[str] = mapped_column(String(32), nullable=False, default="units")
    reorder_threshold: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False, default=100)


class WarehouseInventory(Base, TimestampMixin, SourceTrackingMixin):
    __tablename__ = "warehouse_inventory"
    __table_args__ = (
        UniqueConstraint("warehouse_id", "item_id", name="uq_warehouse_item"),
        CheckConstraint("available_quantity >= 0", name="ck_available_non_negative"),
        CheckConstraint("reserved_quantity >= 0", name="ck_reserved_non_negative"),
        CheckConstraint("damaged_quantity >= 0", name="ck_damaged_non_negative"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    warehouse_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("warehouses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    item_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("inventory_items.id", ondelete="CASCADE"), nullable=False, index=True
    )
    available_quantity: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False, default=0)
    reserved_quantity: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False, default=0)
    damaged_quantity: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False, default=0)
    expiry_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    warehouse: Mapped["Warehouse"] = relationship("Warehouse", back_populates="inventory_records")
    item: Mapped["InventoryItem"] = relationship("InventoryItem")


class InventoryTransaction(Base, TimestampMixin, SourceTrackingMixin):
    __tablename__ = "inventory_transactions"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    warehouse_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("warehouses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    item_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("inventory_items.id", ondelete="CASCADE"), nullable=False, index=True
    )
    transaction_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    quantity: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    previous_available: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    new_available: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    reference_type: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    reference_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid(as_uuid=True), nullable=True)
    performed_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
