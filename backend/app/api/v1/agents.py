import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.agents.workflow import execute_relief_workflow
from app.api.deps import get_current_user, require_permission
from app.core.permissions import Permission
from app.db.session import get_db
from app.events.bus import event_bus, record_audit
from app.models import (
    AIAgentRun,
    ApprovalRequest,
    Delivery,
    DeliveryItem,
    EmergencyRequest,
    InventoryTransaction,
    ReliefAllocation,
    RequestItem,
    Route,
    Vehicle,
    WarehouseInventory,
)
from app.models.users import User
from app.schemas.agents import ApprovalDecisionRequest, ReliefWorkflowRequest

router = APIRouter(tags=["AI Agents & Approvals"])


@router.post("/ai/workflows/relief-response")
async def trigger_relief_workflow(
    payload: ReliefWorkflowRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.AI_WORKFLOW_RUN)),
) -> Dict[str, Any]:
    return await execute_relief_workflow(
        db=db,
        triggered_by=current_user.id,
        disaster_id=payload.disaster_id,
        simulation_id=payload.simulation_id,
        source_type="SIMULATED" if payload.simulation_id else "REAL",
    )


@router.get("/ai/workflows")
async def list_workflows(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    runs = (
        await db.execute(
            select(AIAgentRun).options(selectinload(AIAgentRun.events)).order_by(AIAgentRun.started_at.desc()).limit(25)
        )
    ).scalars().all()
    return [
        {
            "id": str(r.id),
            "workflow_name": r.workflow_name,
            "status": r.status,
            "provider_used": r.provider_used,
            "model_used": r.model_used,
            "source_type": r.source_type,
            "output_summary": r.output_summary,
            "started_at": r.started_at.isoformat(),
            "completed_at": r.completed_at.isoformat() if r.completed_at else None,
            "events_count": len(r.events),
        }
        for r in runs
    ]


@router.get("/ai/workflows/{run_id}")
async def get_workflow_run(
    run_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
) -> Dict[str, Any]:
    run = (
        await db.execute(
            select(AIAgentRun).options(selectinload(AIAgentRun.events)).where(AIAgentRun.id == run_id)
        )
    ).scalar_one_or_none()
    if not run:
        raise HTTPException(status_code=404, detail="Workflow run not found.")

    allocations = (
        await db.execute(select(ReliefAllocation).where(ReliefAllocation.run_id == run.id))
    ).scalars().all()
    approvals = (
        await db.execute(select(ApprovalRequest).where(ApprovalRequest.run_id == run.id))
    ).scalars().all()

    return {
        "id": str(run.id),
        "workflow_name": run.workflow_name,
        "status": run.status,
        "provider_used": run.provider_used,
        "model_used": run.model_used,
        "source_type": run.source_type,
        "output_summary": run.output_summary,
        "started_at": run.started_at.isoformat(),
        "completed_at": run.completed_at.isoformat() if run.completed_at else None,
        "events": [
            {
                "id": str(e.id),
                "agent_name": e.agent_name,
                "status": e.status,
                "confidence": e.confidence,
                "requires_human_approval": e.requires_human_approval,
                "findings": e.findings,
                "recommended_actions": e.recommended_actions,
                "data_sources": e.data_sources,
                "execution_ms": e.execution_ms,
            }
            for e in run.events
        ],
        "allocations": [
            {
                "id": str(a.id),
                "item_name": a.item_name,
                "requested_quantity": float(a.requested_quantity),
                "available_quantity": float(a.available_quantity),
                "allocated_quantity": float(a.allocated_quantity),
                "shortage_quantity": float(a.shortage_quantity),
                "priority_score": a.priority_score,
                "explanation": a.explanation,
                "status": a.status,
            }
            for a in allocations
        ],
        "approvals": [
            {
                "id": str(ap.id),
                "title": ap.title,
                "summary": ap.summary,
                "status": ap.status,
                "proposed_payload": ap.proposed_payload,
            }
            for ap in approvals
        ],
    }


@router.get("/approvals")
async def list_approvals(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    rows = (
        await db.execute(select(ApprovalRequest).order_by(ApprovalRequest.created_at.desc()).limit(30))
    ).scalars().all()
    return [
        {
            "id": str(a.id),
            "run_id": str(a.run_id) if a.run_id else None,
            "approval_type": a.approval_type,
            "title": a.title,
            "summary": a.summary,
            "status": a.status,
            "source_type": a.source_type,
            "proposed_payload": a.proposed_payload,
            "decision_notes": a.decision_notes,
            "decided_at": a.decided_at.isoformat() if a.decided_at else None,
            "created_at": a.created_at.isoformat(),
        }
        for a in rows
    ]


@router.post("/approvals/{approval_id}/approve")
async def approve_relief_plan(
    approval_id: uuid.UUID,
    payload: ApprovalDecisionRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.APPROVAL_DECIDE)),
) -> Dict[str, Any]:
    """
    Human-in-the-loop approval: atomically reserves inventory, assigns vehicles,
    creates routes & deliveries, and updates emergency requests.
    """
    approval = (
        await db.execute(select(ApprovalRequest).where(ApprovalRequest.id == approval_id))
    ).scalar_one_or_none()
    if not approval:
        raise HTTPException(status_code=404, detail="Approval request not found.")
    if approval.status != "PENDING":
        raise HTTPException(status_code=400, detail=f"Approval already decided ({approval.status}).")

    now = datetime.now(timezone.utc)
    proposed = approval.proposed_payload or {}
    allocations = proposed.get("allocations", [])
    vehicle_assignments = proposed.get("vehicle_assignments", [])
    route_recs = proposed.get("route_recommendations", [])

    # 1. Reserve inventory safely without allowing negative stock
    reserved_count = 0
    for alloc in allocations:
        qty = float(alloc.get("allocated_quantity", 0))
        wh_id = alloc.get("warehouse_id")
        item_id = alloc.get("item_id")
        if qty <= 0 or not wh_id or not item_id:
            continue

        wi = (
            await db.execute(
                select(WarehouseInventory).where(
                    WarehouseInventory.warehouse_id == uuid.UUID(wh_id),
                    WarehouseInventory.item_id == uuid.UUID(item_id),
                )
            )
        ).scalar_one_or_none()

        if wi and float(wi.available_quantity) >= qty:
            prev = float(wi.available_quantity)
            wi.available_quantity = prev - qty
            wi.reserved_quantity = float(wi.reserved_quantity) + qty
            db.add(
                InventoryTransaction(
                    warehouse_id=wi.warehouse_id,
                    item_id=wi.item_id,
                    transaction_type="RESERVE",
                    quantity=qty,
                    previous_available=prev,
                    new_available=float(wi.available_quantity),
                    reference_type="approval_request",
                    reference_id=approval.id,
                    performed_by=current_user.id,
                    notes="Reserved via approved AI relief plan",
                    source_type=approval.source_type,
                    simulation_id=approval.simulation_id,
                )
            )
            reserved_count += 1

            # Update RequestItem allocated_quantity
            req_items = (
                await db.execute(
                    select(RequestItem).where(
                        RequestItem.request_id == uuid.UUID(alloc["request_id"]),
                        RequestItem.item_name == alloc["item_name"],
                    )
                )
            ).scalars().all()
            for ri in req_items:
                ri.allocated_quantity = float(ri.allocated_quantity) + qty

    # 2. Mark ReliefAllocation rows APPROVED
    if approval.run_id:
        ra_rows = (
            await db.execute(select(ReliefAllocation).where(ReliefAllocation.run_id == approval.run_id))
        ).scalars().all()
        for ra in ra_rows:
            ra.status = "APPROVED" if float(ra.allocated_quantity) > 0 else "SHORTAGE"

        run = (
            await db.execute(select(AIAgentRun).where(AIAgentRun.id == approval.run_id))
        ).scalar_one_or_none()
        if run:
            run.status = "COMPLETED"

    # 3. Create Routes & Deliveries for Vehicle Assignments
    deliveries_created = 0
    route_by_req = {r.get("request_id"): r for r in route_recs}
    for asgn in vehicle_assignments:
        v_id = uuid.UUID(asgn["vehicle_id"])
        vehicle = (await db.execute(select(Vehicle).where(Vehicle.id == v_id))).scalar_one_or_none()
        if not vehicle:
            continue

        route_data = route_by_req.get(asgn["request_id"], {})
        route_obj = Route(
            origin_name=asgn["warehouse_name"],
            origin_lat=asgn["warehouse_lat"],
            origin_lon=asgn["warehouse_lon"],
            destination_name=asgn["destination_name"],
            destination_lat=asgn["destination_lat"],
            destination_lon=asgn["destination_lon"],
            distance_km=float(route_data.get("distance_km", 45.0)),
            estimated_duration_min=float(route_data.get("estimated_duration_min", 60.0)),
            risk_status=route_data.get("risk_status", "SAFE_AS_REPORTED"),
            risk_score=float(route_data.get("risk_score", 0.15)),
            confidence=float(route_data.get("confidence", 0.75)),
            waypoints=route_data.get("waypoints", []),
            hazards_detected=route_data.get("hazards_detected", []),
            data_source=route_data.get("data_source", "SIMULATED_ROAD_GRAPH"),
            source_type=approval.source_type,
            simulation_id=approval.simulation_id,
        )
        db.add(route_obj)
        await db.flush()

        vehicle.availability = "IN_TRANSIT"
        vehicle.destination_name = asgn["destination_name"]
        vehicle.destination_lat = asgn["destination_lat"]
        vehicle.destination_lon = asgn["destination_lon"]

        del_code = f"DEL-{now.strftime('%Y%m%d')}-{str(uuid.uuid4())[:6].upper()}"
        delivery = Delivery(
            delivery_code=del_code,
            request_id=uuid.UUID(asgn["request_id"]),
            warehouse_id=uuid.UUID(asgn["warehouse_id"]),
            vehicle_id=vehicle.id,
            driver_id=vehicle.driver_id,
            route_id=route_obj.id,
            destination_name=asgn["destination_name"],
            destination_lat=asgn["destination_lat"],
            destination_lon=asgn["destination_lon"],
            status="IN_TRANSIT",
            progress_pct=10.0,
            estimated_arrival_at=now + timedelta(minutes=route_obj.estimated_duration_min),
            tracking_history=[
                {
                    "status": "IN_TRANSIT",
                    "at": now.isoformat(),
                    "note": f"Dispatched {vehicle.registration_number} after human approval",
                }
            ],
            source_type=approval.source_type,
            simulation_id=approval.simulation_id,
        )
        db.add(delivery)
        await db.flush()

        db.add(
            DeliveryItem(
                delivery_id=delivery.id,
                item_id=uuid.UUID(asgn["item_id"]) if asgn.get("item_id") else None,
                item_name=asgn["item_name"],
                quantity=float(asgn["quantity"]),
            )
        )
        deliveries_created += 1

        req = (
            await db.execute(select(EmergencyRequest).where(EmergencyRequest.id == uuid.UUID(asgn["request_id"])))
        ).scalar_one_or_none()
        if req:
            req.status = "IN_TRANSIT"

    approval.status = "APPROVED"
    approval.decided_by = current_user.id
    approval.decided_at = now
    approval.decision_notes = payload.decision_notes or "Approved by human operator."

    await record_audit(
        db,
        action="APPROVAL_APPROVED",
        entity_type="approval_request",
        entity_id=str(approval.id),
        actor_id=current_user.id,
        actor_email=current_user.email,
        actor_role=current_user.role,
        details={"reserved_count": reserved_count, "deliveries_created": deliveries_created},
    )
    await event_bus.publish(
        "DELIVERY_STARTED",
        {"approval_id": str(approval.id), "deliveries_created": deliveries_created},
        db=db,
        notification_title="Relief Plan Approved & Dispatched",
        notification_message=f"{deliveries_created} relief deliveries dispatched with {reserved_count} stock reservations.",
        severity="INFO",
        source_type=approval.source_type,
        link="/logistics",
    )
    await db.commit()

    return {
        "approval_id": str(approval.id),
        "status": "APPROVED",
        "reserved_count": reserved_count,
        "deliveries_created": deliveries_created,
    }


@router.post("/approvals/{approval_id}/reject")
async def reject_relief_plan(
    approval_id: uuid.UUID,
    payload: ApprovalDecisionRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.APPROVAL_DECIDE)),
) -> Dict[str, Any]:
    approval = (
        await db.execute(select(ApprovalRequest).where(ApprovalRequest.id == approval_id))
    ).scalar_one_or_none()
    if not approval:
        raise HTTPException(status_code=404, detail="Approval request not found.")
    if approval.status != "PENDING":
        raise HTTPException(status_code=400, detail=f"Approval already decided ({approval.status}).")

    approval.status = "REJECTED"
    approval.decided_by = current_user.id
    approval.decided_at = datetime.now(timezone.utc)
    approval.decision_notes = payload.decision_notes or "Rejected by human operator."

    if approval.run_id:
        run = (
            await db.execute(select(AIAgentRun).where(AIAgentRun.id == approval.run_id))
        ).scalar_one_or_none()
        if run:
            run.status = "CANCELLED"

    await record_audit(
        db,
        action="APPROVAL_REJECTED",
        entity_type="approval_request",
        entity_id=str(approval.id),
        actor_id=current_user.id,
        actor_email=current_user.email,
        actor_role=current_user.role,
    )
    await db.commit()
    return {"approval_id": str(approval.id), "status": "REJECTED"}
