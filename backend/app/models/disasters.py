import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, GeoPoint, SourceTrackingMixin, TimestampMixin, utcnow


class Disaster(Base, TimestampMixin, SourceTrackingMixin):
    __tablename__ = "disasters"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    location_name: Mapped[str] = mapped_column(String(255), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    geom: Mapped[Optional[str]] = mapped_column(GeoPoint(), nullable=True)
    severity: Mapped[str] = mapped_column(String(32), nullable=False, default="MODERATE", index=True)
    affected_radius_km: Mapped[float] = mapped_column(Float, nullable=False, default=15.0)
    estimated_affected_population: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    data_source: Mapped[str] = mapped_column(String(128), nullable=False, default="OPERATOR_REPORT")
    source_classification: Mapped[str] = mapped_column(
        String(64), nullable=False, default="MANUAL_ENTRY"
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="ACTIVE", index=True)

    affected_locations: Mapped[list["AffectedLocation"]] = relationship(
        "AffectedLocation", back_populates="disaster", cascade="all, delete-orphan"
    )


class AffectedLocation(Base, TimestampMixin, SourceTrackingMixin):
    __tablename__ = "affected_locations"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    disaster_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("disasters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    location_type: Mapped[str] = mapped_column(String(64), nullable=False, default="VILLAGE")
    district: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    geom: Mapped[Optional[str]] = mapped_column(GeoPoint(), nullable=True)
    estimated_population: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    severity: Mapped[str] = mapped_column(String(32), nullable=False, default="MODERATE")
    accessibility_status: Mapped[str] = mapped_column(
        String(64), nullable=False, default="ACCESSIBLE"
    )

    disaster: Mapped["Disaster"] = relationship("Disaster", back_populates="affected_locations")
