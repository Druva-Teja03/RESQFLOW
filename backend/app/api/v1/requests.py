import uuid
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_user, require_permission
from app.core.permissions import Permission
from app.db.base import make_wkt_point
from app.db.session import get_db
from app.events.bus import event_bus, record_audit
from app.models.requests import EmergencyRequest, RequestItem
from app.models.users import User
from app.schemas.requests import (
    EmergencyRequestCreate,
    EmergencyRequestRead,
    EmergencyRequestStatusUpdate,
)

router = APIRouter(prefix="/emergency-requests", tags=["Emergency Requests"])


@router.get("", response_model=List[EmergencyRequestRead])
async def list_requests(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    priority: Optional[str] = None,
    disaster_id: Optional[uuid.UUID] = None,
    search: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
) -> List[EmergencyRequestRead]:
    stmt = (
        select(EmergencyRequest)
        .options(selectinload(EmergencyRequest.items))
        .order_by(EmergencyRequest.created_at.desc())
    )
    if status_filter:
        stmt = stmt.where(EmergencyRequest.status == status_filter)
    if priority:
        stmt = stmt.where(EmergencyRequest.priority == priority)
    if disaster_id:
        stmt = stmt.where(EmergencyRequest.disaster_id == disaster_id)
    if search:
        stmt = stmt.where(EmergencyRequest.location_name.ilike(f"%{search}%"))

    rows = (await db.execute(stmt)).scalars().all()
    return [EmergencyRequestRead.model_validate(r) for r in rows]


@router.post("", response_model=EmergencyRequestRead, status_code=status.HTTP_201_CREATED)
async def create_request(
    payload: EmergencyRequestCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.REQUEST_CREATE)),
) -> EmergencyRequestRead:
    now = datetime.now(timezone.utc)
    req_code = f"REQ-{now.strftime('%Y%m%d')}-{str(uuid.uuid4())[:6].upper()}"

    req = EmergencyRequest(
        request_code=req_code,
        requester_id=current_user.id,
        requester_name=current_user.full_name,
        disaster_id=payload.disaster_id,
        affected_location_id=payload.affected_location_id,
        category=payload.category.upper(),
        location_name=payload.location_name,
        latitude=payload.latitude,
        longitude=payload.longitude,
        geom=make_wkt_point(payload.latitude, payload.longitude),
        affected_population=payload.affected_population,
        priority=payload.priority.upper(),
        description=payload.description,
        supporting_evidence=payload.supporting_evidence,
        assigned_organisation_id=current_user.organisation_id,
        status="SUBMITTED",
        status_history=[
            {
                "status": "SUBMITTED",
                "at": now.isoformat(),
                "actor": current_user.email,
                "note": "Emergency request submitted",
            }
        ],
        source_type="REAL",
    )
    db.add(req)
    await db.flush()

    for item in payload.items:
        db.add(
            RequestItem(
                request_id=req.id,
                item_name=item.item_name,
                category=item.category.upper(),
                unit=item.unit,
                requested_quantity=item.requested_quantity,
            )
        )

    await record_audit(
        db,
        action="EMERGENCY_REQUEST_CREATED",
        entity_type="emergency_request",
        entity_id=str(req.id),
        actor_id=current_user.id,
        actor_email=current_user.email,
        actor_role=current_user.role,
        details={"request_code": req_code, "priority": req.priority},
    )
    await event_bus.publish(
        "EMERGENCY_REQUEST_CREATED",
        {"id": str(req.id), "request_code": req_code, "priority": req.priority},
        db=db,
        notification_title=f"New {req.priority} Request ({req_code})",
        notification_message=f"Relief request submitted for {req.location_name}.",
        severity="CRITICAL" if req.priority == "CRITICAL" else "WARNING",
        source_type="REAL",
        link="/emergency-requests",
    )
    await db.commit()

    refreshed = (
        await db.execute(
            select(EmergencyRequest)
            .options(selectinload(EmergencyRequest.items))
            .where(EmergencyRequest.id == req.id)
        )
    ).scalar_one()
    return EmergencyRequestRead.model_validate(refreshed)


@router.patch("/{request_id}/status", response_model=EmergencyRequestRead)
async def update_request_status(
    request_id: uuid.UUID,
    payload: EmergencyRequestStatusUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.REQUEST_APPROVE)),
) -> EmergencyRequestRead:
    req = (
        await db.execute(
            select(EmergencyRequest)
            .options(selectinload(EmergencyRequest.items))
            .where(EmergencyRequest.id == request_id)
        )
    ).scalar_one_or_none()
    if not req:
        raise HTTPException(status_code=404, detail="Emergency request not found.")

    new_status = payload.status.upper()
    req.status = new_status
    if payload.priority:
        req.priority = payload.priority.upper()

    history = list(req.status_history or [])
    history.append(
        {
            "status": new_status,
            "at": datetime.now(timezone.utc).isoformat(),
            "actor": current_user.email,
            "note": payload.note or f"Status updated to {new_status}",
        }
    )
    req.status_history = history

    await record_audit(
        db,
        action="EMERGENCY_REQUEST_STATUS_UPDATED",
        entity_type="emergency_request",
        entity_id=str(req.id),
        actor_id=current_user.id,
        actor_email=current_user.email,
        actor_role=current_user.role,
        details={"new_status": new_status, "note": payload.note},
    )
    await event_bus.publish(
        "REQUEST_APPROVED" if new_status == "APPROVED" else "REQUEST_UPDATED",
        {"id": str(req.id), "status": new_status},
        db=db,
        source_type=req.source_type,
    )
    await db.commit()
    await db.refresh(req)
    return EmergencyRequestRead.model_validate(req)
