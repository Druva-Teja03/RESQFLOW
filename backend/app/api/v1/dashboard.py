from typing import Any, Dict

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import (
    AffectedLocation,
    AIAgentRun,
    ApprovalRequest,
    Delivery,
    Disaster,
    EmergencyRequest,
    InventoryItem,
    Notification,
    RouteHazard,
    Vehicle,
    Warehouse,
    WarehouseInventory,
)
from app.models.users import User

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/overview")
async def get_dashboard_overview(
    include_simulated: bool = Query(default=True),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
) -> Dict[str, Any]:
    source_filter = [True] if include_simulated else [Disaster.source_type == "REAL"]

    active_disasters = (
        await db.execute(
            select(func.count(Disaster.id)).where(Disaster.status == "ACTIVE", *source_filter)
        )
    ).scalar() or 0

    loc_filter = [True] if include_simulated else [AffectedLocation.source_type == "REAL"]
    affected_locations = (
        await db.execute(select(func.count(AffectedLocation.id)).where(*loc_filter))
    ).scalar() or 0

    req_filter = [True] if include_simulated else [EmergencyRequest.source_type == "REAL"]
    pending_requests = (
        await db.execute(
            select(func.count(EmergencyRequest.id)).where(
                EmergencyRequest.status.in_(
                    ["SUBMITTED", "UNDER_REVIEW", "APPROVED", "RESOURCE_ALLOCATION"]
                ),
                *req_filter,
            )
        )
    ).scalar() or 0

    total_available_supplies = float(
        (await db.execute(select(func.coalesce(func.sum(WarehouseInventory.available_quantity), 0)))).scalar()
        or 0
    )

    active_vehicles = (
        await db.execute(
            select(func.count(Vehicle.id)).where(Vehicle.operational_status == "ACTIVE")
        )
    ).scalar() or 0

    deliveries_in_progress = (
        await db.execute(
            select(func.count(Delivery.id)).where(
                Delivery.status.in_(["ASSIGNED", "IN_TRANSIT", "DELAYED"])
            )
        )
    ).scalar() or 0

    completed_deliveries = (
        await db.execute(select(func.count(Delivery.id)).where(Delivery.status == "DELIVERED"))
    ).scalar() or 0

    # Critical resource shortages (warehouse inventory below reorder threshold)
    inv_rows = (
        await db.execute(
            select(WarehouseInventory, InventoryItem)
            .join(InventoryItem, WarehouseInventory.item_id == InventoryItem.id)
        )
    ).all()
    critical_shortages = sum(
        1
        for wi, item in inv_rows
        if float(wi.available_quantity) < float(item.reorder_threshold)
    )

    # Severity distribution
    sev_rows = (
        await db.execute(
            select(Disaster.severity, func.count(Disaster.id))
            .where(Disaster.status == "ACTIVE", *source_filter)
            .group_by(Disaster.severity)
        )
    ).all()
    severity_distribution = {row[0]: row[1] for row in sev_rows}

    # Resource availability by category
    cat_rows = (
        await db.execute(
            select(InventoryItem.category, func.coalesce(func.sum(WarehouseInventory.available_quantity), 0))
            .join(WarehouseInventory, WarehouseInventory.item_id == InventoryItem.id)
            .group_by(InventoryItem.category)
        )
    ).all()
    resource_by_category = [
        {"category": row[0], "available_quantity": float(row[1])} for row in cat_rows
    ]

    # Recent Emergency Requests
    recent_reqs = (
        await db.execute(
            select(EmergencyRequest)
            .where(*req_filter)
            .order_by(EmergencyRequest.created_at.desc())
            .limit(6)
        )
    ).scalars().all()

    # Fleet status breakdown
    fleet_rows = (
        await db.execute(select(Vehicle.availability, func.count(Vehicle.id)).group_by(Vehicle.availability))
    ).all()
    fleet_status = {row[0]: row[1] for row in fleet_rows}
    delayed_deliveries = (
        await db.execute(select(func.count(Delivery.id)).where(Delivery.status == "DELAYED"))
    ).scalar() or 0
    fleet_status["DELAYED_DELIVERIES"] = delayed_deliveries

    # Recent AI Agent Runs
    recent_runs = (
        await db.execute(select(AIAgentRun).order_by(AIAgentRun.started_at.desc()).limit(5))
    ).scalars().all()

    # Operational Alerts / Notifications
    alerts = (
        await db.execute(select(Notification).order_by(Notification.created_at.desc()).limit(8))
    ).scalars().all()

    pending_approvals = (
        await db.execute(select(func.count(ApprovalRequest.id)).where(ApprovalRequest.status == "PENDING"))
    ).scalar() or 0

    active_hazards = (
        await db.execute(select(func.count(RouteHazard.id)).where(RouteHazard.status == "ACTIVE"))
    ).scalar() or 0

    warehouse_count = (
        await db.execute(select(func.count(Warehouse.id)).where(Warehouse.is_deleted.is_(False)))
    ).scalar() or 0

    return {
        "kpis": {
            "active_disasters": active_disasters,
            "affected_locations": affected_locations,
            "pending_requests": pending_requests,
            "available_supplies": total_available_supplies,
            "active_vehicles": active_vehicles,
            "deliveries_in_progress": deliveries_in_progress,
            "completed_deliveries": completed_deliveries,
            "critical_shortages": critical_shortages,
            "pending_approvals": pending_approvals,
            "active_hazards": active_hazards,
            "warehouses": warehouse_count,
        },
        "severity_distribution": severity_distribution,
        "resource_by_category": resource_by_category,
        "fleet_status": fleet_status,
        "recent_requests": [
            {
                "id": str(r.id),
                "request_code": r.request_code,
                "location_name": r.location_name,
                "priority": r.priority,
                "category": r.category,
                "status": r.status,
                "affected_population": r.affected_population,
                "source_type": r.source_type,
                "created_at": r.created_at.isoformat(),
            }
            for r in recent_reqs
        ],
        "recent_ai_runs": [
            {
                "id": str(run.id),
                "workflow_name": run.workflow_name,
                "status": run.status,
                "provider_used": run.provider_used,
                "source_type": run.source_type,
                "started_at": run.started_at.isoformat(),
                "completed_at": run.completed_at.isoformat() if run.completed_at else None,
            }
            for run in recent_runs
        ],
        "alerts": [
            {
                "id": str(a.id),
                "title": a.title,
                "message": a.message,
                "severity": a.severity,
                "category": a.category,
                "source_type": a.source_type,
                "is_read": a.is_read,
                "link": a.link,
                "created_at": a.created_at.isoformat(),
            }
            for a in alerts
        ],
    }
