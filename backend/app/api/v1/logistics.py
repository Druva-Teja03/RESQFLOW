import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_user, require_permission
from app.core.permissions import Permission
from app.db.base import make_wkt_point
from app.db.session import get_db
from app.events.bus import event_bus, record_audit
from app.integrations.maps import compute_route_with_risk
from app.models.disasters import Disaster
from app.models.logistics import Delivery, DeliveryItem, Driver, RouteHazard, Vehicle
from app.models.users import User
from app.schemas.logistics import (
    DeliveryCreate,
    DeliveryStatusUpdate,
    RouteRecommendRequest,
    VehicleCreate,
    VehicleGPSUpdate,
)

router = APIRouter(tags=["Fleet, Routes & Deliveries"])


@router.get("/vehicles")
async def list_vehicles(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    vehicles = (
        await db.execute(
            select(Vehicle).options(selectinload(Vehicle.driver)).order_by(Vehicle.registration_number)
        )
    ).scalars().all()
    return [
        {
            "id": str(v.id),
            "registration_number": v.registration_number,
            "vehicle_type": v.vehicle_type,
            "capacity_units": float(v.capacity_units),
            "driver_id": str(v.driver_id) if v.driver_id else None,
            "driver_name": v.driver.full_name if v.driver else "Unassigned",
            "current_location_name": v.current_location_name,
            "latitude": v.latitude,
            "longitude": v.longitude,
            "destination_name": v.destination_name,
            "destination_lat": v.destination_lat,
            "destination_lon": v.destination_lon,
            "availability": v.availability,
            "operational_status": v.operational_status,
            "fuel_level_pct": v.fuel_level_pct,
            "gps_source": v.gps_source,
            "last_gps_update": v.last_gps_update.isoformat() if v.last_gps_update else None,
            "source_type": v.source_type,
        }
        for v in vehicles
    ]


@router.post("/vehicles", status_code=status.HTTP_201_CREATED)
async def create_vehicle(
    payload: VehicleCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.FLEET_WRITE)),
) -> Dict[str, Any]:
    v = Vehicle(
        registration_number=payload.registration_number.upper(),
        vehicle_type=payload.vehicle_type.upper(),
        capacity_units=payload.capacity_units,
        driver_id=payload.driver_id,
        current_location_name=payload.current_location_name,
        latitude=payload.latitude,
        longitude=payload.longitude,
        geom=make_wkt_point(payload.latitude, payload.longitude),
        availability="AVAILABLE",
        operational_status="ACTIVE",
        gps_source="MANUAL",
        last_gps_update=datetime.now(timezone.utc),
        source_type="REAL",
    )
    db.add(v)
    await db.flush()
    await record_audit(
        db,
        action="VEHICLE_CREATED",
        entity_type="vehicle",
        entity_id=str(v.id),
        actor_id=current_user.id,
        actor_email=current_user.email,
        actor_role=current_user.role,
    )
    await db.commit()
    return {"id": str(v.id), "registration_number": v.registration_number}


@router.patch("/vehicles/{vehicle_id}/gps")
async def update_vehicle_gps(
    vehicle_id: uuid.UUID,
    payload: VehicleGPSUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission(Permission.DELIVERY_GPS_UPDATE)),
) -> Dict[str, Any]:
    v = (await db.execute(select(Vehicle).where(Vehicle.id == vehicle_id))).scalar_one_or_none()
    if not v:
        raise HTTPException(status_code=404, detail="Vehicle not found.")
    v.latitude = payload.latitude
    v.longitude = payload.longitude
    v.geom = make_wkt_point(payload.latitude, payload.longitude)
    if payload.location_name:
        v.current_location_name = payload.location_name
    v.gps_source = payload.gps_source
    v.last_gps_update = datetime.now(timezone.utc)
    await db.commit()
    return {"id": str(v.id), "latitude": v.latitude, "longitude": v.longitude, "gps_source": v.gps_source}


@router.get("/drivers")
async def list_drivers(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    drivers = (await db.execute(select(Driver).order_by(Driver.full_name))).scalars().all()
    return [
        {
            "id": str(d.id),
            "full_name": d.full_name,
            "phone": d.phone,
            "license_number": d.license_number,
            "status": d.status,
        }
        for d in drivers
    ]


@router.get("/route-hazards")
async def list_hazards(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    hazards = (
        await db.execute(select(RouteHazard).where(RouteHazard.status == "ACTIVE").order_by(RouteHazard.created_at.desc()))
    ).scalars().all()
    return [
        {
            "id": str(h.id),
            "title": h.title,
            "hazard_type": h.hazard_type,
            "severity": h.severity,
            "latitude": h.latitude,
            "longitude": h.longitude,
            "radius_km": h.radius_km,
            "status": h.status,
            "description": h.description,
            "source_type": h.source_type,
        }
        for h in hazards
    ]


@router.post("/route-planning/recommend")
async def recommend_route(
    payload: RouteRecommendRequest,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
) -> Dict[str, Any]:
    hazards = (
        await db.execute(select(RouteHazard).where(RouteHazard.status == "ACTIVE"))
    ).scalars().all()
    disasters = (
        await db.execute(select(Disaster).where(Disaster.status == "ACTIVE"))
    ).scalars().all()

    hazard_dicts = [
        {
            "id": str(h.id),
            "title": h.title,
            "hazard_type": h.hazard_type,
            "severity": h.severity,
            "latitude": h.latitude,
            "longitude": h.longitude,
            "radius_km": h.radius_km,
            "status": h.status,
        }
        for h in hazards
    ]
    disaster_dicts = [
        {
            "id": str(d.id),
            "name": d.name,
            "severity": d.severity,
            "latitude": d.latitude,
            "longitude": d.longitude,
            "affected_radius_km": d.affected_radius_km,
            "status": d.status,
        }
        for d in disasters
    ]

    return await compute_route_with_risk(
        origin_lat=payload.origin_lat,
        origin_lon=payload.origin_lon,
        origin_name=payload.origin_name,
        dest_lat=payload.destination_lat,
        dest_lon=payload.destination_lon,
        dest_name=payload.destination_name,
        hazards=hazard_dicts,
        disasters=disaster_dicts,
        vehicle_type=payload.vehicle_type,
    )


@router.get("/deliveries")
async def list_deliveries(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    deliveries = (
        await db.execute(
            select(Delivery)
            .options(
                selectinload(Delivery.items),
                selectinload(Delivery.route),
                selectinload(Delivery.vehicle),
            )
            .order_by(Delivery.created_at.desc())
        )
    ).scalars().all()

    return [
        {
            "id": str(d.id),
            "delivery_code": d.delivery_code,
            "request_id": str(d.request_id),
            "warehouse_id": str(d.warehouse_id) if d.warehouse_id else None,
            "vehicle_id": str(d.vehicle_id) if d.vehicle_id else None,
            "vehicle_reg": d.vehicle.registration_number if d.vehicle else None,
            "vehicle_lat": d.vehicle.latitude if d.vehicle else None,
            "vehicle_lon": d.vehicle.longitude if d.vehicle else None,
            "destination_name": d.destination_name,
            "destination_lat": d.destination_lat,
            "destination_lon": d.destination_lon,
            "status": d.status,
            "progress_pct": d.progress_pct,
            "estimated_arrival_at": d.estimated_arrival_at.isoformat() if d.estimated_arrival_at else None,
            "actual_arrival_at": d.actual_arrival_at.isoformat() if d.actual_arrival_at else None,
            "tracking_history": d.tracking_history,
            "source_type": d.source_type,
            "route": (
                {
                    "id": str(d.route.id),
                    "distance_km": d.route.distance_km,
                    "estimated_duration_min": d.route.estimated_duration_min,
                    "risk_status": d.route.risk_status,
                    "waypoints": d.route.waypoints,
                    "data_source": d.route.data_source,
                }
                if d.route
                else None
            ),
            "items": [
                {
                    "item_name": item.item_name,
                    "quantity": float(item.quantity),
                    "delivered_quantity": float(item.delivered_quantity),
                }
                for item in d.items
            ],
        }
        for d in deliveries
    ]


@router.post("/deliveries", status_code=status.HTTP_201_CREATED)
async def create_delivery(
    payload: DeliveryCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DELIVERY_WRITE)),
) -> Dict[str, Any]:
    now = datetime.now(timezone.utc)
    code = f"DEL-{now.strftime('%Y%m%d')}-{str(uuid.uuid4())[:6].upper()}"
    delivery = Delivery(
        delivery_code=code,
        request_id=payload.request_id,
        warehouse_id=payload.warehouse_id,
        vehicle_id=payload.vehicle_id,
        destination_name=payload.destination_name,
        destination_lat=payload.destination_lat,
        destination_lon=payload.destination_lon,
        status="ASSIGNED" if payload.vehicle_id else "CREATED",
        estimated_arrival_at=now + timedelta(hours=3),
        tracking_history=[{"status": "CREATED", "at": now.isoformat(), "note": "Delivery scheduled"}],
        source_type="REAL",
    )
    db.add(delivery)
    await db.flush()

    for it in payload.items:
        db.add(
            DeliveryItem(
                delivery_id=delivery.id,
                item_name=it.get("item_name", "Relief Supply"),
                quantity=float(it.get("quantity", 1)),
            )
        )

    await record_audit(
        db,
        action="DELIVERY_CREATED",
        entity_type="delivery",
        entity_id=str(delivery.id),
        actor_id=current_user.id,
        actor_email=current_user.email,
        actor_role=current_user.role,
    )
    await db.commit()
    return {"id": str(delivery.id), "delivery_code": code, "status": delivery.status}


@router.patch("/deliveries/{delivery_id}/status")
async def update_delivery_status(
    delivery_id: uuid.UUID,
    payload: DeliveryStatusUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.DELIVERY_WRITE)),
) -> Dict[str, Any]:
    delivery = (
        await db.execute(
            select(Delivery).options(selectinload(Delivery.vehicle)).where(Delivery.id == delivery_id)
        )
    ).scalar_one_or_none()
    if not delivery:
        raise HTTPException(status_code=404, detail="Delivery not found.")

    now = datetime.now(timezone.utc)
    new_status = payload.status.upper()
    delivery.status = new_status
    if payload.progress_pct is not None:
        delivery.progress_pct = payload.progress_pct
    if new_status == "DELIVERED":
        delivery.progress_pct = 100.0
        delivery.actual_arrival_at = now
        if delivery.vehicle:
            delivery.vehicle.availability = "AVAILABLE"

    hist = list(delivery.tracking_history or [])
    hist.append(
        {
            "status": new_status,
            "at": now.isoformat(),
            "note": payload.note or f"Delivery status updated to {new_status}",
        }
    )
    delivery.tracking_history = hist

    await event_bus.publish(
        f"DELIVERY_{new_status}",
        {"id": str(delivery.id), "delivery_code": delivery.delivery_code, "status": new_status},
        db=db,
        notification_title=f"Delivery {delivery.delivery_code}: {new_status}",
        notification_message=f"Destination: {delivery.destination_name}",
        severity="INFO" if new_status == "DELIVERED" else "WARNING",
        source_type=delivery.source_type,
        link="/logistics",
    )
    await db.commit()
    return {"id": str(delivery.id), "status": delivery.status, "progress_pct": delivery.progress_pct}
