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
from app.events.bus import record_audit
from app.models.inventory import InventoryItem
from app.models.suppliers import Supplier, SupplierInventory, SupplierOrder
from app.models.users import User
from app.schemas.logistics import SupplierCreate, SupplierOrderCreate
from app.utils.geo import haversine_km

router = APIRouter(prefix="/suppliers", tags=["Suppliers"])


@router.get("")
async def list_suppliers(
    item_category: Optional[str] = None,
    near_lat: Optional[float] = Query(default=None),
    near_lon: Optional[float] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    suppliers = (
        await db.execute(
            select(Supplier)
            .options(selectinload(Supplier.inventory_items).selectinload(SupplierInventory.item))
            .order_by(Supplier.name)
        )
    ).scalars().all()

    results: List[Dict[str, Any]] = []
    for s in suppliers:
        inv_list = []
        for si in s.inventory_items:
            if item_category and si.item and si.item.category != item_category:
                continue
            inv_list.append(
                {
                    "item_id": str(si.item_id),
                    "item_name": si.item.name if si.item else "Unknown",
                    "category": si.item.category if si.item else "OTHER",
                    "available_quantity": float(si.available_quantity),
                    "lead_time_hours": si.lead_time_hours,
                }
            )
        if item_category and not inv_list:
            continue

        dist = (
            haversine_km(near_lat, near_lon, s.latitude, s.longitude)
            if near_lat is not None and near_lon is not None
            else None
        )
        results.append(
            {
                "id": str(s.id),
                "name": s.name,
                "organisation_type": s.organisation_type,
                "contact_person": s.contact_person,
                "phone": s.phone,
                "email": s.email,
                "address": s.address,
                "location_name": s.location_name,
                "latitude": s.latitude,
                "longitude": s.longitude,
                "delivery_capability": s.delivery_capability,
                "verification_status": s.verification_status,
                "operating_status": s.operating_status,
                "source_type": s.source_type,
                "distance_km": dist,
                "inventory": inv_list,
            }
        )

    if near_lat is not None and near_lon is not None:
        results.sort(key=lambda x: x["distance_km"] if x["distance_km"] is not None else 99999)
    return results


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_supplier(
    payload: SupplierCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.SUPPLIER_WRITE)),
) -> Dict[str, Any]:
    sup = Supplier(
        name=payload.name,
        organisation_type=payload.organisation_type.upper(),
        contact_person=payload.contact_person,
        phone=payload.phone,
        email=payload.email,
        address=payload.address,
        location_name=payload.location_name,
        latitude=payload.latitude,
        longitude=payload.longitude,
        geom=make_wkt_point(payload.latitude, payload.longitude),
        delivery_capability=payload.delivery_capability,
        source_type="REAL",
    )
    db.add(sup)
    await db.flush()
    await record_audit(
        db,
        action="SUPPLIER_CREATED",
        entity_type="supplier",
        entity_id=str(sup.id),
        actor_id=current_user.id,
        actor_email=current_user.email,
        actor_role=current_user.role,
    )
    await db.commit()
    return {"id": str(sup.id), "name": sup.name}


@router.get("/orders")
async def list_supplier_orders(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    rows = (
        await db.execute(
            select(SupplierOrder, Supplier, InventoryItem)
            .join(Supplier, SupplierOrder.supplier_id == Supplier.id)
            .join(InventoryItem, SupplierOrder.item_id == InventoryItem.id)
            .order_by(SupplierOrder.created_at.desc())
        )
    ).all()
    return [
        {
            "id": str(o.id),
            "order_code": o.order_code,
            "supplier_id": str(o.supplier_id),
            "supplier_name": s.name,
            "item_id": str(o.item_id),
            "item_name": item.name,
            "quantity": float(o.quantity),
            "status": o.status,
            "notes": o.notes,
            "source_type": o.source_type,
            "created_at": o.created_at.isoformat(),
        }
        for o, s, item in rows
    ]


@router.post("/orders", status_code=status.HTTP_201_CREATED)
async def create_proposed_supplier_order(
    payload: SupplierOrderCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.SUPPLIER_WRITE)),
) -> Dict[str, Any]:
    """Supplier orders are always created as PROPOSED until an authorised user confirms them."""
    code = f"PO-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{str(uuid.uuid4())[:6].upper()}"
    order = SupplierOrder(
        order_code=code,
        supplier_id=payload.supplier_id,
        item_id=payload.item_id,
        request_id=payload.request_id,
        quantity=payload.quantity,
        status="PROPOSED",
        notes=payload.notes,
        source_type="REAL",
    )
    db.add(order)
    await db.flush()
    await record_audit(
        db,
        action="SUPPLIER_ORDER_PROPOSED",
        entity_type="supplier_order",
        entity_id=str(order.id),
        actor_id=current_user.id,
        actor_email=current_user.email,
        actor_role=current_user.role,
    )
    await db.commit()
    return {"id": str(order.id), "order_code": code, "status": "PROPOSED"}


@router.post("/orders/{order_id}/confirm")
async def confirm_supplier_order(
    order_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.APPROVAL_DECIDE)),
) -> Dict[str, Any]:
    order = (await db.execute(select(SupplierOrder).where(SupplierOrder.id == order_id))).scalar_one_or_none()
    if not order:
        raise HTTPException(status_code=404, detail="Supplier order not found.")
    order.status = "CONFIRMED"
    order.approved_by = current_user.id
    await record_audit(
        db,
        action="SUPPLIER_ORDER_CONFIRMED",
        entity_type="supplier_order",
        entity_id=str(order.id),
        actor_id=current_user.id,
        actor_email=current_user.email,
        actor_role=current_user.role,
    )
    await db.commit()
    return {"id": str(order.id), "status": "CONFIRMED"}
