import csv
import io
import uuid
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_permission
from app.core.permissions import Permission
from app.db.session import get_db
from app.events.bus import event_bus
from app.models import (
    AIAgentRun,
    AuditLog,
    Delivery,
    Disaster,
    EmergencyRequest,
    InventoryItem,
    Notification,
    ReliefAllocation,
    Warehouse,
    WarehouseInventory,
)
from app.models.users import User

router = APIRouter(tags=["Analytics, Notifications & Events"])


@router.get("/analytics/overview")
async def get_analytics_overview(
    include_simulated: bool = Query(default=True),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission(Permission.ANALYTICS_READ)),
) -> Dict[str, Any]:
    dis_filter = [True] if include_simulated else [Disaster.source_type == "REAL"]
    req_filter = [True] if include_simulated else [EmergencyRequest.source_type == "REAL"]

    disasters_by_cat = [
        {"category": r[0], "count": r[1]}
        for r in (
            await db.execute(
                select(Disaster.category, func.count(Disaster.id)).where(*dis_filter).group_by(Disaster.category)
            )
        ).all()
    ]

    requests_by_priority = [
        {"priority": r[0], "count": r[1]}
        for r in (
            await db.execute(
                select(EmergencyRequest.priority, func.count(EmergencyRequest.id))
                .where(*req_filter)
                .group_by(EmergencyRequest.priority)
            )
        ).all()
    ]

    allocations_by_status = [
        {"status": r[0], "count": r[1], "total_allocated": float(r[2] or 0), "total_shortage": float(r[3] or 0)}
        for r in (
            await db.execute(
                select(
                    ReliefAllocation.status,
                    func.count(ReliefAllocation.id),
                    func.sum(ReliefAllocation.allocated_quantity),
                    func.sum(ReliefAllocation.shortage_quantity),
                ).group_by(ReliefAllocation.status)
            )
        ).all()
    ]

    # Warehouse utilisation
    whs = (await db.execute(select(Warehouse).where(Warehouse.is_deleted.is_(False)))).scalars().all()
    warehouse_utilisation = []
    for wh in whs:
        invs = (
            await db.execute(select(WarehouseInventory).where(WarehouseInventory.warehouse_id == wh.id))
        ).scalars().all()
        used = sum(float(i.available_quantity) + float(i.reserved_quantity) for i in invs)
        cap = float(wh.storage_capacity_units) or 1.0
        warehouse_utilisation.append(
            {
                "warehouse": wh.name,
                "used_units": used,
                "capacity_units": cap,
                "utilisation_pct": round(min(100.0, (used / cap) * 100.0), 1),
            }
        )

    # Delivery metrics
    deliveries = (await db.execute(select(Delivery))).scalars().all()
    total_del = len(deliveries)
    delivered_count = sum(1 for d in deliveries if d.status == "DELIVERED")
    delayed_count = sum(1 for d in deliveries if d.status == "DELAYED")
    completion_rate = round((delivered_count / total_del) * 100.0, 1) if total_del else 0.0

    # Agent success rate
    runs = (await db.execute(select(AIAgentRun))).scalars().all()
    total_runs = len(runs)
    success_runs = sum(1 for r in runs if r.status in ("COMPLETED", "WAITING_FOR_APPROVAL"))
    agent_success_rate = round((success_runs / total_runs) * 100.0, 1) if total_runs else 100.0

    # Inventory availability by item
    inv_summary = [
        {
            "item_name": r[0],
            "category": r[1],
            "available": float(r[2] or 0),
            "reserved": float(r[3] or 0),
        }
        for r in (
            await db.execute(
                select(
                    InventoryItem.name,
                    InventoryItem.category,
                    func.sum(WarehouseInventory.available_quantity),
                    func.sum(WarehouseInventory.reserved_quantity),
                )
                .join(WarehouseInventory, WarehouseInventory.item_id == InventoryItem.id)
                .group_by(InventoryItem.name, InventoryItem.category)
            )
        ).all()
    ]

    return {
        "include_simulated": include_simulated,
        "disasters_by_category": disasters_by_cat,
        "requests_by_priority": requests_by_priority,
        "allocations_by_status": allocations_by_status,
        "warehouse_utilisation": warehouse_utilisation,
        "inventory_summary": inv_summary,
        "delivery_metrics": {
            "total": total_del,
            "delivered": delivered_count,
            "delayed": delayed_count,
            "completion_rate_pct": completion_rate,
        },
        "agent_metrics": {
            "total_runs": total_runs,
            "successful_runs": success_runs,
            "success_rate_pct": agent_success_rate,
        },
    }


@router.get("/analytics/export/csv")
async def export_allocations_csv(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission(Permission.ANALYTICS_READ)),
) -> StreamingResponse:
    rows = (await db.execute(select(ReliefAllocation).order_by(ReliefAllocation.created_at.desc()))).scalars().all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "Allocation ID",
            "Item Name",
            "Requested Qty",
            "Available Qty",
            "Allocated Qty",
            "Shortage Qty",
            "Priority Score",
            "Status",
            "Source Type",
            "Explanation",
        ]
    )
    for r in rows:
        writer.writerow(
            [
                str(r.id),
                r.item_name,
                float(r.requested_quantity),
                float(r.available_quantity),
                float(r.allocated_quantity),
                float(r.shortage_quantity),
                r.priority_score,
                r.status,
                r.source_type,
                r.explanation,
            ]
        )
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=resqflow_allocations_report.csv"},
    )


@router.get("/notifications")
async def list_notifications(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    rows = (
        await db.execute(select(Notification).order_by(Notification.created_at.desc()).limit(30))
    ).scalars().all()
    return [
        {
            "id": str(n.id),
            "title": n.title,
            "message": n.message,
            "severity": n.severity,
            "category": n.category,
            "source_type": n.source_type,
            "is_read": n.is_read,
            "link": n.link,
            "created_at": n.created_at.isoformat(),
        }
        for n in rows
    ]


@router.post("/notifications/{notification_id}/read")
async def mark_notification_read(
    notification_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
) -> Dict[str, str]:
    n = (await db.execute(select(Notification).where(Notification.id == notification_id))).scalar_one_or_none()
    if n:
        n.is_read = True
        await db.commit()
    return {"status": "ok"}


@router.get("/audit-logs")
async def list_audit_logs(
    limit: int = Query(default=50, le=200),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission(Permission.AUDIT_READ)),
) -> List[Dict[str, Any]]:
    rows = (
        await db.execute(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit))
    ).scalars().all()
    return [
        {
            "id": str(a.id),
            "actor_email": a.actor_email,
            "actor_role": a.actor_role,
            "action": a.action,
            "entity_type": a.entity_type,
            "entity_id": a.entity_id,
            "details": a.details,
            "created_at": a.created_at.isoformat(),
        }
        for a in rows
    ]


@router.get("/events")
async def stream_events() -> StreamingResponse:
    """Server-Sent Events endpoint for real-time operational updates."""
    return StreamingResponse(
        event_bus.stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
