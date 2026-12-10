import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import (
    CheckConstraint,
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

if TYPE_CHECKING:
    from app.models.inventory import InventoryItem


class Supplier(Base, TimestampMixin, SourceTrackingMixin):
    __tablename__ = "suppliers"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(200), nullable=False, unique=True)
    organisation_type: Mapped[str] = mapped_column(String(64), nullable=False, default="NGO")
    contact_person: Mapped[str] = mapped_column(String(200), nullable=False)
    phone: Mapped[str] = mapped_column(String(50), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    address: Mapped[str] = mapped_column(Text, nullable=False)
    location_name: Mapped[str] = mapped_column(String(200), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    geom: Mapped[Optional[str]] = mapped_column(GeoPoint(), nullable=True)
    delivery_capability: Mapped[str] = mapped_column(
        String(100), nullable=False, default="OWN_FLEET"
    )
    verification_status: Mapped[str] = mapped_column(String(32), nullable=False, default="VERIFIED")
    operating_status: Mapped[str] = mapped_column(String(32), nullable=False, default="ACTIVE")

    inventory_items: Mapped[list["SupplierInventory"]] = relationship(
        "SupplierInventory", back_populates="supplier", cascade="all, delete-orphan"
    )


class SupplierInventory(Base, TimestampMixin):
    __tablename__ = "supplier_inventory"
    __table_args__ = (
        UniqueConstraint("supplier_id", "item_id", name="uq_supplier_item"),
        CheckConstraint("available_quantity >= 0", name="ck_supplier_qty_non_negative"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    supplier_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("suppliers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    item_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("inventory_items.id", ondelete="CASCADE"), nullable=False, index=True
    )
    available_quantity: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False, default=0)
    lead_time_hours: Mapped[float] = mapped_column(Float, nullable=False, default=6.0)

    supplier: Mapped["Supplier"] = relationship("Supplier", back_populates="inventory_items")
    item: Mapped["InventoryItem"] = relationship("InventoryItem")  # type: ignore[name-defined]


class SupplierOrder(Base, TimestampMixin, SourceTrackingMixin):
    __tablename__ = "supplier_orders"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    supplier_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("suppliers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    item_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("inventory_items.id", ondelete="CASCADE"), nullable=False
    )
    request_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("emergency_requests.id", ondelete="SET NULL"), nullable=True
    )
    quantity: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="PROPOSED", index=True)
    approved_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
