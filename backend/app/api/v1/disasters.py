import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_user, require_permission
from app.core.permissions import Permission
from app.db.base import make_wkt_point
from app.db.session import get_db
from app.events.bus import event_bus, record_audit
from app.integrations.weather import fetch_weather_for_location
from app.models.disasters import AffectedLocation, Disaster
from app.models.users import User
from app.schemas.disasters import (
    AffectedLocationCreate,
    AffectedLocationRead,
    DisasterCreate,
    DisasterRead,
    DisasterUpdate,
)

router = APIRouter(prefix="/disasters", tags=["Disasters"])


@router.get("", response_model=List[DisasterRead])
async def list_disasters(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    severity: Optional[str] = None,
    source_type: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
) -> List[DisasterRead]:
    stmt = (
        select(Disaster)
        .options(selectinload(Disaster.affected_locations))
        .order_by(Disaster.created_at.desc())
    )
    if status_filter:
        stmt = stmt.where(Disaster.status == status_filter)
    if severity:
        stmt = stmt.where(Disaster.severity == severity)
    if source_type:
        stmt = stmt.where(Disaster.source_type == source_type)

    disasters = (await db.execute(stmt)).scalars().all()
    return [DisasterRead.model_validate(d) for d in disasters]


@router.post("", response_model=DisasterRead, status_code=status.HTTP_201_CREATED)
async def create_disaster(
    payload: DisasterCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DISASTER_WRITE)),
) -> DisasterRead:
    code = f"DIS-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{str(uuid.uuid4())[:6].upper()}"
    disaster = Disaster(
        code=code,
        name=payload.name,
        category=payload.category.upper(),
        description=payload.description,
        location_name=payload.location_name,
        latitude=payload.latitude,
        longitude=payload.longitude,
        geom=make_wkt_point(payload.latitude, payload.longitude),
        severity=payload.severity.upper(),
        affected_radius_km=payload.affected_radius_km,
        estimated_affected_population=payload.estimated_affected_population,
        data_source=payload.data_source,
        source_classification=payload.source_classification,
        status="ACTIVE",
        source_type="REAL",
    )
    db.add(disaster)
    await db.flush()

    await record_audit(
        db,
        action="DISASTER_CREATED",
        entity_type="disaster",
        entity_id=str(disaster.id),
        actor_id=current_user.id,
        actor_email=current_user.email,
        actor_role=current_user.role,
        details={"code": code, "severity": disaster.severity},
    )
    await event_bus.publish(
        "DISASTER_CREATED",
        {"id": str(disaster.id), "name": disaster.name, "severity": disaster.severity},
        db=db,
        notification_title=f"New Disaster Alert: {disaster.name}",
        notification_message=f"{disaster.category} ({disaster.severity}) reported at {disaster.location_name}.",
        severity="CRITICAL" if disaster.severity == "CRITICAL" else "WARNING",
        source_type="REAL",
        link="/disaster-monitoring",
    )
    await db.commit()

    refreshed = (
        await db.execute(
            select(Disaster)
            .options(selectinload(Disaster.affected_locations))
            .where(Disaster.id == disaster.id)
        )
    ).scalar_one()
    return DisasterRead.model_validate(refreshed)


@router.get("/{disaster_id}", response_model=DisasterRead)
async def get_disaster(
    disaster_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
) -> DisasterRead:
    disaster = (
        await db.execute(
            select(Disaster)
            .options(selectinload(Disaster.affected_locations))
            .where(Disaster.id == disaster_id)
        )
    ).scalar_one_or_none()
    if not disaster:
        raise HTTPException(status_code=404, detail="Disaster not found.")
    return DisasterRead.model_validate(disaster)


@router.patch("/{disaster_id}", response_model=DisasterRead)
async def update_disaster(
    disaster_id: uuid.UUID,
    payload: DisasterUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DISASTER_WRITE)),
) -> DisasterRead:
    disaster = (
        await db.execute(
            select(Disaster)
            .options(selectinload(Disaster.affected_locations))
            .where(Disaster.id == disaster_id)
        )
    ).scalar_one_or_none()
    if not disaster:
        raise HTTPException(status_code=404, detail="Disaster not found.")

    update_data = payload.model_dump(exclude_unset=True)
    for k, v in update_data.items():
        if k in ("severity", "category", "status") and isinstance(v, str):
            v = v.upper()
        setattr(disaster, k, v)

    if payload.status and payload.status.upper() in ("RESOLVED", "CLOSED"):
        disaster.resolved_at = datetime.now(timezone.utc)

    await record_audit(
        db,
        action="DISASTER_UPDATED",
        entity_type="disaster",
        entity_id=str(disaster.id),
        actor_id=current_user.id,
        actor_email=current_user.email,
        actor_role=current_user.role,
        details=update_data,
    )
    await event_bus.publish(
        "DISASTER_UPDATED",
        {"id": str(disaster.id), "status": disaster.status, "severity": disaster.severity},
        db=db,
        source_type=disaster.source_type,
    )
    await db.commit()
    await db.refresh(disaster)
    return DisasterRead.model_validate(disaster)


@router.post("/{disaster_id}/locations", response_model=AffectedLocationRead, status_code=201)
async def add_affected_location(
    disaster_id: uuid.UUID,
    payload: AffectedLocationCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission(Permission.DISASTER_WRITE)),
) -> AffectedLocationRead:
    disaster = (await db.execute(select(Disaster).where(Disaster.id == disaster_id))).scalar_one_or_none()
    if not disaster:
        raise HTTPException(status_code=404, detail="Disaster not found.")

    loc = AffectedLocation(
        disaster_id=disaster.id,
        name=payload.name,
        location_type=payload.location_type,
        district=payload.district,
        latitude=payload.latitude,
        longitude=payload.longitude,
        geom=make_wkt_point(payload.latitude, payload.longitude),
        estimated_population=payload.estimated_population,
        severity=payload.severity.upper(),
        accessibility_status=payload.accessibility_status,
        source_type=disaster.source_type,
        simulation_id=disaster.simulation_id,
    )
    db.add(loc)
    await db.commit()
    await db.refresh(loc)
    return AffectedLocationRead.model_validate(loc)


@router.get("/weather/live")
async def get_weather_monitoring(
    latitude: float = Query(default=12.9716, ge=-90, le=90),
    longitude: float = Query(default=77.5946, ge=-180, le=180),
    location_name: str = Query(default="Bengaluru, Karnataka"),
    _: User = Depends(get_current_user),
) -> Dict[str, Any]:
    return await fetch_weather_for_location(latitude, longitude, location_name)
