import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Numeric, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, SourceTrackingMixin, TimestampMixin, utcnow


class AIAgentRun(Base, TimestampMixin, SourceTrackingMixin):
    __tablename__ = "ai_agent_runs"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workflow_name: Mapped[str] = mapped_column(String(128), nullable=False, default="relief_response")
    disaster_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("disasters.id", ondelete="SET NULL"), nullable=True, index=True
    )
    triggered_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    provider_used: Mapped[str] = mapped_column(String(64), nullable=False, default="RULE_BASED")
    model_used: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="PENDING", index=True)
    input_payload: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    output_summary: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    events: Mapped[list["AIAgentEvent"]] = relationship(
        "AIAgentEvent", back_populates="run", cascade="all, delete-orphan"
    )


class AIAgentEvent(Base, TimestampMixin):
    __tablename__ = "ai_agent_events"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("ai_agent_runs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    agent_name: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="COMPLETED")
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.8)
    requires_human_approval: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    findings: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    recommended_actions: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    data_sources: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    raw_output: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    execution_ms: Mapped[int] = mapped_column(nullable=False, default=0)

    run: Mapped["AIAgentRun"] = relationship("AIAgentRun", back_populates="events")


class ReliefAllocation(Base, TimestampMixin, SourceTrackingMixin):
    __tablename__ = "relief_allocations"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("ai_agent_runs.id", ondelete="SET NULL"), nullable=True, index=True
    )
    request_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("emergency_requests.id", ondelete="CASCADE"), nullable=False, index=True
    )
    warehouse_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("warehouses.id", ondelete="SET NULL"), nullable=True
    )
    supplier_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("suppliers.id", ondelete="SET NULL"), nullable=True
    )
    vehicle_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("vehicles.id", ondelete="SET NULL"), nullable=True
    )
    item_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("inventory_items.id", ondelete="SET NULL"), nullable=True
    )
    item_name: Mapped[str] = mapped_column(String(200), nullable=False)
    requested_quantity: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    available_quantity: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    allocated_quantity: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    shortage_quantity: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False, default=0)
    priority_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="PROPOSED", index=True)


class ApprovalRequest(Base, TimestampMixin, SourceTrackingMixin):
    __tablename__ = "approval_requests"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    run_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("ai_agent_runs.id", ondelete="SET NULL"), nullable=True, index=True
    )
    approval_type: Mapped[str] = mapped_column(String(64), nullable=False, default="RELIEF_PLAN")
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    proposed_payload: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="PENDING", index=True)
    requested_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    decided_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    decided_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    decision_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
