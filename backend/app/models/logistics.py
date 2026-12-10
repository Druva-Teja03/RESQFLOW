import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Numeric, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, GeoPoint, SourceTrackingMixin, TimestampMixin


class Driver(Base, TimestampMixin, SourceTrackingMixin):
    __tablename__ = "drivers"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    phone: Mapped[str] = mapped_column(String(50), nullable=False)
    license_number: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="AVAILABLE")


class Vehicle(Base, TimestampMixin, SourceTrackingMixin):
    __tablename__ = "vehicles"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    registration_number: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    vehicle_type: Mapped[str] = mapped_column(String(64), nullable=False, default="MINI_TRUCK")
    capacity_units: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False, default=500)
    driver_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("drivers.id", ondelete="SET NULL"), nullable=True
    )
    current_location_name: Mapped[str] = mapped_column(String(200), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    geom: Mapped[Optional[str]] = mapped_column(GeoPoint(), nullable=True)
    destination_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    destination_lat: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    destination_lon: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    availability: Mapped[str] = mapped_column(String(32), nullable=False, default="AVAILABLE", index=True)
    operational_status: Mapped[str] = mapped_column(String(32), nullable=False, default="ACTIVE")
    fuel_level_pct: Mapped[float] = mapped_column(Float, nullable=False, default=90.0)
    gps_source: Mapped[str] = mapped_column(String(32), nullable=False, default="SIMULATED")
    last_gps_update: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    driver: Mapped[Optional["Driver"]] = relationship("Driver")


class Route(Base, TimestampMixin, SourceTrackingMixin):
    __tablename__ = "routes"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    origin_name: Mapped[str] = mapped_column(String(200), nullable=False)
    origin_lat: Mapped[float] = mapped_column(Float, nullable=False)
    origin_lon: Mapped[float] = mapped_column(Float, nullable=False)
    destination_name: Mapped[str] = mapped_column(String(200), nullable=False)
    destination_lat: Mapped[float] = mapped_column(Float, nullable=False)
    destination_lon: Mapped[float] = mapped_column(Float, nullable=False)
    distance_km: Mapped[float] = mapped_column(Float, nullable=False)
    estimated_duration_min: Mapped[float] = mapped_column(Float, nullable=False)
    risk_status: Mapped[str] = mapped_column(String(32), nullable=False, default="SAFE_AS_REPORTED")
    risk_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.1)
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.8)
    waypoints: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    hazards_detected: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    data_source: Mapped[str] = mapped_column(String(64), nullable=False, default="SIMULATED_ROAD_GRAPH")


class RouteHazard(Base, TimestampMixin, SourceTrackingMixin):
    __tablename__ = "route_hazards"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    hazard_type: Mapped[str] = mapped_column(String(64), nullable=False, default="ROAD_CLOSURE")
    severity: Mapped[str] = mapped_column(String(32), nullable=False, default="HIGH")
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    geom: Mapped[Optional[str]] = mapped_column(GeoPoint(), nullable=True)
    radius_km: Mapped[float] = mapped_column(Float, nullable=False, default=2.0)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="ACTIVE", index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class Delivery(Base, TimestampMixin, SourceTrackingMixin):
    __tablename__ = "deliveries"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    delivery_code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    request_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("emergency_requests.id", ondelete="CASCADE"), nullable=False, index=True
    )
    warehouse_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("warehouses.id", ondelete="SET NULL"), nullable=True
    )
    vehicle_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("vehicles.id", ondelete="SET NULL"), nullable=True, index=True
    )
    driver_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("drivers.id", ondelete="SET NULL"), nullable=True
    )
    route_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("routes.id", ondelete="SET NULL"), nullable=True
    )
    destination_name: Mapped[str] = mapped_column(String(200), nullable=False)
    destination_lat: Mapped[float] = mapped_column(Float, nullable=False)
    destination_lon: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="CREATED", index=True)
    progress_pct: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    estimated_arrival_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    actual_arrival_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    tracking_history: Mapped[List[Dict[str, Any]]] = mapped_column(
        JSON, nullable=False, default=list
    )

    items: Mapped[list["DeliveryItem"]] = relationship(
        "DeliveryItem", back_populates="delivery", cascade="all, delete-orphan"
    )
    route: Mapped[Optional["Route"]] = relationship("Route")
    vehicle: Mapped[Optional["Vehicle"]] = relationship("Vehicle")


class DeliveryItem(Base, TimestampMixin):
    __tablename__ = "delivery_items"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    delivery_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("deliveries.id", ondelete="CASCADE"), nullable=False, index=True
    )
    item_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("inventory_items.id", ondelete="SET NULL"), nullable=True
    )
    item_name: Mapped[str] = mapped_column(String(200), nullable=False)
    quantity: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    delivered_quantity: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False, default=0)

    delivery: Mapped["Delivery"] = relationship("Delivery", back_populates="items")
