import uuid
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_permission
from app.core.permissions import Permission
from app.db.base import make_wkt_point
from app.db.session import get_db
from app.events.bus import event_bus, record_audit
from app.models.inventory import (
    InventoryItem,
    InventoryTransaction,
    Warehouse,
    WarehouseInventory,
)
from app.models.users import User
from app.schemas.inventory import (
    InventoryRecordRead,
    InventoryTransactionCreate,
    InventoryTransactionRead,
    WarehouseCreate,
    WarehouseRead,
    WarehouseUpdate,
)

router = APIRouter(tags=["Inventory & Warehouses"])


@router.get("/warehouses", response_model=List[WarehouseRead])
async def list_warehouses(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
) -> List[WarehouseRead]:
    warehouses = (
        await db.execute(select(Warehouse).where(Warehouse.is_deleted.is_(False)).order_by(Warehouse.name))
    ).scalars().all()

    results: List[WarehouseRead] = []
    for wh in warehouses:
        inv_rows = (
            await db.execute(select(WarehouseInventory).where(WarehouseInventory.warehouse_id == wh.id))
        ).scalars().all()
        total_avail = sum(float(r.available_quantity) for r in inv_rows)
        total_resv = sum(float(r.reserved_quantity) for r in inv_rows)
        cap = float(wh.storage_capacity_units) or 1.0
        util = round(min(100.0, ((total_avail + total_resv) / cap) * 100.0), 1)
        results.append(
            WarehouseRead(
                id=wh.id,
                name=wh.name,
                address=wh.address,
                latitude=wh.latitude,
                longitude=wh.longitude,
                contact_person=wh.contact_person,
                contact_phone=wh.contact_phone,
                contact_email=wh.contact_email,
                storage_capacity_units=float(wh.storage_capacity_units),
                operating_status=wh.operating_status,
                source_type=wh.source_type,
                total_available_units=total_avail,
                total_reserved_units=total_resv,
                utilisation_pct=util,
            )
        )
    return results


@router.post("/warehouses", response_model=WarehouseRead, status_code=status.HTTP_201_CREATED)
async def create_warehouse(
    payload: WarehouseCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.WAREHOUSE_WRITE)),
) -> WarehouseRead:
    wh = Warehouse(
        name=payload.name,
        address=payload.address,
        latitude=payload.latitude,
        longitude=payload.longitude,
        geom=make_wkt_point(payload.latitude, payload.longitude),
        contact_person=payload.contact_person,
        contact_phone=payload.contact_phone,
        contact_email=payload.contact_email,
        storage_capacity_units=payload.storage_capacity_units,
        operating_status="OPERATIONAL",
        organisation_id=current_user.organisation_id,
        source_type="REAL",
    )
    db.add(wh)
    await db.flush()
    await record_audit(
        db,
        action="WAREHOUSE_CREATED",
        entity_type="warehouse",
        entity_id=str(wh.id),
        actor_id=current_user.id,
        actor_email=current_user.email,
        actor_role=current_user.role,
    )
    await db.commit()
    return WarehouseRead(
        id=wh.id,
        name=wh.name,
        address=wh.address,
        latitude=wh.latitude,
        longitude=wh.longitude,
        contact_person=wh.contact_person,
        contact_phone=wh.contact_phone,
        contact_email=wh.contact_email,
        storage_capacity_units=float(wh.storage_capacity_units),
        operating_status=wh.operating_status,
        source_type=wh.source_type,
    )


@router.patch("/warehouses/{warehouse_id}", response_model=WarehouseRead)
async def update_warehouse(
    warehouse_id: uuid.UUID,
    payload: WarehouseUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.WAREHOUSE_WRITE)),
) -> WarehouseRead:
    wh = (await db.execute(select(Warehouse).where(Warehouse.id == warehouse_id))).scalar_one_or_none()
    if not wh or wh.is_deleted:
        raise HTTPException(status_code=404, detail="Warehouse not found.")

    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(wh, k, v)

    await record_audit(
        db,
        action="WAREHOUSE_UPDATED",
        entity_type="warehouse",
        entity_id=str(wh.id),
        actor_id=current_user.id,
        actor_email=current_user.email,
        actor_role=current_user.role,
    )
    await db.commit()
    return WarehouseRead(
        id=wh.id,
        name=wh.name,
        address=wh.address,
        latitude=wh.latitude,
        longitude=wh.longitude,
        contact_person=wh.contact_person,
        contact_phone=wh.contact_phone,
        contact_email=wh.contact_email,
        storage_capacity_units=float(wh.storage_capacity_units),
        operating_status=wh.operating_status,
        source_type=wh.source_type,
    )


@router.delete("/warehouses/{warehouse_id}")
async def delete_warehouse(
    warehouse_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.WAREHOUSE_WRITE)),
) -> Dict[str, str]:
    wh = (await db.execute(select(Warehouse).where(Warehouse.id == warehouse_id))).scalar_one_or_none()
    if not wh or wh.is_deleted:
        raise HTTPException(status_code=404, detail="Warehouse not found.")

    # Safeguard: prevent deleting warehouse with reserved stock
    reserved_sum = sum(
        float(r.reserved_quantity)
        for r in (
            await db.execute(select(WarehouseInventory).where(WarehouseInventory.warehouse_id == wh.id))
        ).scalars().all()
    )
    if reserved_sum > 0:
        raise HTTPException(
            status_code=400,
            detail="Cannot delete warehouse with active reserved stock. Release reservations first.",
        )

    wh.is_deleted = True
    await record_audit(
        db,
        action="WAREHOUSE_DELETED",
        entity_type="warehouse",
        entity_id=str(wh.id),
        actor_id=current_user.id,
        actor_email=current_user.email,
        actor_role=current_user.role,
    )
    await db.commit()
    return {"message": "Warehouse archived."}


@router.get("/inventory/catalog")
async def list_inventory_catalog(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    items = (await db.execute(select(InventoryItem).order_by(InventoryItem.name))).scalars().all()
    return [
        {
            "id": str(i.id),
            "sku": i.sku,
            "name": i.name,
            "category": i.category,
            "unit": i.unit,
            "reorder_threshold": float(i.reorder_threshold),
        }
        for i in items
    ]


@router.get("/inventory", response_model=List[InventoryRecordRead])
async def list_inventory(
    warehouse_id: Optional[uuid.UUID] = None,
    category: Optional[str] = None,
    low_stock_only: bool = Query(default=False),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
) -> List[InventoryRecordRead]:
    stmt = (
        select(WarehouseInventory, Warehouse, InventoryItem)
        .join(Warehouse, WarehouseInventory.warehouse_id == Warehouse.id)
        .join(InventoryItem, WarehouseInventory.item_id == InventoryItem.id)
        .where(Warehouse.is_deleted.is_(False))
        .order_by(Warehouse.name, InventoryItem.name)
    )
    if warehouse_id:
        stmt = stmt.where(WarehouseInventory.warehouse_id == warehouse_id)
    if category:
        stmt = stmt.where(InventoryItem.category == category)

    rows = (await db.execute(stmt)).all()
    results: List[InventoryRecordRead] = []
    for wi, wh, item in rows:
        avail = float(wi.available_quantity)
        thresh = float(item.reorder_threshold)
        is_low = avail < thresh
        if low_stock_only and not is_low:
            continue
        results.append(
            InventoryRecordRead(
                id=wi.id,
                warehouse_id=wh.id,
                warehouse_name=wh.name,
                item_id=item.id,
                sku=item.sku,
                item_name=item.name,
                category=item.category,
                unit=item.unit,
                available_quantity=avail,
                reserved_quantity=float(wi.reserved_quantity),
                damaged_quantity=float(wi.damaged_quantity),
                reorder_threshold=thresh,
                is_low_stock=is_low,
                expiry_date=wi.expiry_date,
                source_type=wi.source_type,
                updated_at=wi.updated_at,
            )
        )
    return results


@router.post("/inventory/transactions", response_model=InventoryTransactionRead, status_code=201)
async def create_inventory_transaction(
    payload: InventoryTransactionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.INVENTORY_WRITE)),
) -> InventoryTransactionRead:
    tx_type = payload.transaction_type.upper()
    valid_types = {"ADD", "REMOVE", "RESERVE", "RELEASE", "ADJUST", "TRANSFER"}
    if tx_type not in valid_types:
        raise HTTPException(status_code=400, detail=f"Invalid transaction_type. Must be one of {valid_types}")

    wi = (
        await db.execute(
            select(WarehouseInventory).where(
                WarehouseInventory.warehouse_id == payload.warehouse_id,
                WarehouseInventory.item_id == payload.item_id,
            )
        )
    ).scalar_one_or_none()

    if not wi:
        if tx_type in ("ADD", "ADJUST"):
            wi = WarehouseInventory(
                warehouse_id=payload.warehouse_id,
                item_id=payload.item_id,
                available_quantity=0,
                reserved_quantity=0,
                damaged_quantity=0,
                source_type="REAL",
            )
            db.add(wi)
            await db.flush()
        else:
            raise HTTPException(status_code=404, detail="Inventory record not found in specified warehouse.")

    prev_avail = float(wi.available_quantity)
    qty = float(payload.quantity)

    if tx_type == "ADD":
        wi.available_quantity = prev_avail + qty
    elif tx_type == "REMOVE":
        if prev_avail < qty:
            raise HTTPException(status_code=400, detail="Insufficient available quantity; stock cannot become negative.")
        wi.available_quantity = prev_avail - qty
    elif tx_type == "RESERVE":
        if prev_avail < qty:
            raise HTTPException(status_code=400, detail="Insufficient available quantity to reserve.")
        wi.available_quantity = prev_avail - qty
        wi.reserved_quantity = float(wi.reserved_quantity) + qty
    elif tx_type == "RELEASE":
        if float(wi.reserved_quantity) < qty:
            raise HTTPException(status_code=400, detail="Cannot release more than reserved quantity.")
        wi.reserved_quantity = float(wi.reserved_quantity) - qty
        wi.available_quantity = prev_avail + qty
    elif tx_type == "ADJUST":
        wi.available_quantity = qty
    elif tx_type == "TRANSFER":
        if not payload.target_warehouse_id:
            raise HTTPException(status_code=400, detail="target_warehouse_id is required for TRANSFER.")
        if prev_avail < qty:
            raise HTTPException(status_code=400, detail="Insufficient available quantity for transfer.")
        wi.available_quantity = prev_avail - qty

        target_wi = (
            await db.execute(
                select(WarehouseInventory).where(
                    WarehouseInventory.warehouse_id == payload.target_warehouse_id,
                    WarehouseInventory.item_id == payload.item_id,
                )
            )
        ).scalar_one_or_none()
        if not target_wi:
            target_wi = WarehouseInventory(
                warehouse_id=payload.target_warehouse_id,
                item_id=payload.item_id,
                available_quantity=0,
                reserved_quantity=0,
                damaged_quantity=0,
                source_type="REAL",
            )
            db.add(target_wi)
            await db.flush()
        target_prev = float(target_wi.available_quantity)
        target_wi.available_quantity = target_prev + qty
        db.add(
            InventoryTransaction(
                warehouse_id=payload.target_warehouse_id,
                item_id=payload.item_id,
                transaction_type="TRANSFER_IN",
                quantity=qty,
                previous_available=target_prev,
                new_available=float(target_wi.available_quantity),
                performed_by=current_user.id,
                notes=payload.notes or f"Transfer from warehouse {payload.warehouse_id}",
                source_type="REAL",
            )
        )

    new_avail = float(wi.available_quantity)
    tx = InventoryTransaction(
        warehouse_id=payload.warehouse_id,
        item_id=payload.item_id,
        transaction_type=tx_type,
        quantity=qty,
        previous_available=prev_avail,
        new_available=new_avail,
        performed_by=current_user.id,
        notes=payload.notes,
        source_type="REAL",
    )
    db.add(tx)
    await db.flush()

    await record_audit(
        db,
        action=f"INVENTORY_{tx_type}",
        entity_type="warehouse_inventory",
        entity_id=str(wi.id),
        actor_id=current_user.id,
        actor_email=current_user.email,
        actor_role=current_user.role,
        details={"quantity": qty, "previous": prev_avail, "new": new_avail},
    )
    await event_bus.publish(
        "INVENTORY_CHANGED",
        {"warehouse_id": str(payload.warehouse_id), "item_id": str(payload.item_id), "new_available": new_avail},
        db=db,
        source_type="REAL",
    )
    await db.commit()
    await db.refresh(tx)
    return InventoryTransactionRead.model_validate(tx)


@router.get("/inventory/transactions", response_model=List[InventoryTransactionRead])
async def list_inventory_transactions(
    limit: int = Query(default=50, le=200),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
) -> List[InventoryTransactionRead]:
    rows = (
        await db.execute(select(InventoryTransaction).order_by(InventoryTransaction.created_at.desc()).limit(limit))
    ).scalars().all()
    return [InventoryTransactionRead.model_validate(r) for r in rows]
