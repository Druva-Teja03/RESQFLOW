import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from langgraph.graph import END, START, StateGraph
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.agents.schemas import ReliefWorkflowState
from app.agents.specialists import (
    delivery_monitoring_agent,
    disaster_intelligence_agent,
    fleet_management_agent,
    inventory_intelligence_agent,
    relief_allocation_agent,
    route_intelligence_agent,
    situation_assessment_agent,
    supervisor_orchestrator_agent,
    supplier_coordination_agent,
)
from app.events.bus import event_bus, record_audit
from app.models import (
    AffectedLocation,
    AIAgentEvent,
    AIAgentRun,
    ApprovalRequest,
    Delivery,
    Disaster,
    EmergencyRequest,
    InventoryItem,
    ReliefAllocation,
    RouteHazard,
    Supplier,
    SupplierInventory,
    SupplierOrder,
    Vehicle,
    Warehouse,
    WarehouseInventory,
)


def build_relief_graph():
    graph = StateGraph(ReliefWorkflowState)
    graph.add_node("disaster_intelligence", disaster_intelligence_agent)
    graph.add_node("situation_assessment", situation_assessment_agent)
    graph.add_node("inventory_intelligence", inventory_intelligence_agent)
    graph.add_node("relief_allocation", relief_allocation_agent)
    graph.add_node("supplier_coordination", supplier_coordination_agent)
    graph.add_node("fleet_management", fleet_management_agent)
    graph.add_node("route_intelligence", route_intelligence_agent)
    graph.add_node("delivery_monitoring", delivery_monitoring_agent)
    graph.add_node("supervisor_orchestrator", supervisor_orchestrator_agent)

    graph.add_edge(START, "disaster_intelligence")
    graph.add_edge("disaster_intelligence", "situation_assessment")
    graph.add_edge("situation_assessment", "inventory_intelligence")
    graph.add_edge("inventory_intelligence", "relief_allocation")
    graph.add_edge("relief_allocation", "supplier_coordination")
    graph.add_edge("supplier_coordination", "fleet_management")
    graph.add_edge("fleet_management", "route_intelligence")
    graph.add_edge("route_intelligence", "delivery_monitoring")
    graph.add_edge("delivery_monitoring", "supervisor_orchestrator")
    graph.add_edge("supervisor_orchestrator", END)

    return graph.compile()


relief_workflow_graph = build_relief_graph()


async def execute_relief_workflow(
    db: AsyncSession,
    triggered_by: Optional[uuid.UUID] = None,
    disaster_id: Optional[uuid.UUID] = None,
    simulation_id: Optional[uuid.UUID] = None,
    source_type: str = "REAL",
) -> Dict[str, Any]:
    """Load operational state from DB, execute 9-agent LangGraph workflow, persist run & approval."""
    run = AIAgentRun(
        workflow_name="relief_response",
        disaster_id=disaster_id,
        triggered_by=triggered_by,
        status="RUNNING",
        source_type=source_type,
        simulation_id=simulation_id,
        input_payload={
            "disaster_id": str(disaster_id) if disaster_id else None,
            "simulation_id": str(simulation_id) if simulation_id else None,
        },
    )
    db.add(run)
    await db.flush()

    await event_bus.publish(
        "AGENT_STARTED",
        {"run_id": str(run.id), "workflow": "relief_response"},
        db=db,
        source_type=source_type,
    )

    # Load operational context
    dis_stmt = select(Disaster).where(Disaster.status == "ACTIVE")
    if disaster_id:
        dis_stmt = dis_stmt.where(Disaster.id == disaster_id)
    disasters = (await db.execute(dis_stmt)).scalars().all()

    loc_stmt = select(AffectedLocation)
    if disaster_id:
        loc_stmt = loc_stmt.where(AffectedLocation.disaster_id == disaster_id)
    locations = (await db.execute(loc_stmt)).scalars().all()

    req_stmt = (
        select(EmergencyRequest)
        .options(selectinload(EmergencyRequest.items))
        .where(
            EmergencyRequest.status.in_(
                ["SUBMITTED", "UNDER_REVIEW", "APPROVED", "RESOURCE_ALLOCATION"]
            )
        )
    )
    if disaster_id:
        req_stmt = req_stmt.where(EmergencyRequest.disaster_id == disaster_id)
    requests = (await db.execute(req_stmt)).scalars().all()

    warehouses = (
        await db.execute(select(Warehouse).where(Warehouse.is_deleted.is_(False)))
    ).scalars().all()

    inv_rows = (
        await db.execute(
            select(WarehouseInventory, Warehouse, InventoryItem)
            .join(Warehouse, WarehouseInventory.warehouse_id == Warehouse.id)
            .join(InventoryItem, WarehouseInventory.item_id == InventoryItem.id)
            .where(Warehouse.is_deleted.is_(False))
        )
    ).all()

    suppliers = (
        await db.execute(
            select(Supplier)
            .options(selectinload(Supplier.inventory_items).selectinload(SupplierInventory.item))
        )
    ).scalars().all()

    vehicles = (await db.execute(select(Vehicle))).scalars().all()
    hazards = (await db.execute(select(RouteHazard).where(RouteHazard.status == "ACTIVE"))).scalars().all()
    deliveries = (await db.execute(select(Delivery))).scalars().all()

    initial_state: ReliefWorkflowState = {
        "run_id": str(run.id),
        "disaster_id": str(disaster_id) if disaster_id else None,
        "simulation_id": str(simulation_id) if simulation_id else None,
        "source_type": source_type,
        "disasters": [
            {
                "id": str(d.id),
                "code": d.code,
                "name": d.name,
                "category": d.category,
                "severity": d.severity,
                "latitude": d.latitude,
                "longitude": d.longitude,
                "location_name": d.location_name,
                "affected_radius_km": d.affected_radius_km,
                "status": d.status,
            }
            for d in disasters
        ],
        "affected_locations": [
            {
                "id": str(location.id),
                "name": location.name,
                "latitude": location.latitude,
                "longitude": location.longitude,
                "estimated_population": location.estimated_population,
                "severity": location.severity,
            }
            for location in locations
        ],
        "requests": [
            {
                "id": str(r.id),
                "request_code": r.request_code,
                "location_name": r.location_name,
                "latitude": r.latitude,
                "longitude": r.longitude,
                "affected_population": r.affected_population,
                "priority": r.priority,
                "items": [
                    {
                        "item_name": it.item_name,
                        "category": it.category,
                        "requested_quantity": float(it.requested_quantity),
                        "allocated_quantity": float(it.allocated_quantity),
                    }
                    for it in r.items
                ],
            }
            for r in requests
        ],
        "warehouses": [
            {
                "id": str(w.id),
                "name": w.name,
                "latitude": w.latitude,
                "longitude": w.longitude,
            }
            for w in warehouses
        ],
        "inventory": [
            {
                "warehouse_id": str(wh.id),
                "warehouse_name": wh.name,
                "item_id": str(item.id),
                "item_name": item.name,
                "category": item.category,
                "available_quantity": float(wi.available_quantity),
                "reserved_quantity": float(wi.reserved_quantity),
                "reorder_threshold": float(item.reorder_threshold),
            }
            for wi, wh, item in inv_rows
        ],
        "suppliers": [
            {
                "id": str(s.id),
                "name": s.name,
                "latitude": s.latitude,
                "longitude": s.longitude,
                "inventory": [
                    {
                        "item_id": str(si.item_id),
                        "item_name": si.item.name if si.item else "",
                        "available_quantity": float(si.available_quantity),
                        "lead_time_hours": si.lead_time_hours,
                    }
                    for si in s.inventory_items
                ],
            }
            for s in suppliers
        ],
        "vehicles": [
            {
                "id": str(v.id),
                "registration_number": v.registration_number,
                "vehicle_type": v.vehicle_type,
                "capacity_units": float(v.capacity_units),
                "latitude": v.latitude,
                "longitude": v.longitude,
                "availability": v.availability,
            }
            for v in vehicles
        ],
        "hazards": [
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
        ],
        "deliveries": [
            {
                "delivery_code": d.delivery_code,
                "destination_name": d.destination_name,
                "status": d.status,
                "progress_pct": d.progress_pct,
            }
            for d in deliveries
        ],
        "agent_outputs": [],
    }

    try:
        final_state = await relief_workflow_graph.ainvoke(initial_state)

        for ev in final_state.get("agent_outputs", []):
            db.add(
                AIAgentEvent(
                    run_id=run.id,
                    agent_name=ev["agent"],
                    status=ev["status"],
                    confidence=ev["confidence"],
                    requires_human_approval=ev["requires_human_approval"],
                    findings=ev["findings"],
                    recommended_actions=ev["recommended_actions"],
                    data_sources=ev["data_sources"],
                    raw_output=ev,
                    execution_ms=ev["execution_ms"],
                )
            )

        # Persist proposed relief allocations
        for alloc in final_state.get("proposed_allocations", []):
            db.add(
                ReliefAllocation(
                    run_id=run.id,
                    request_id=uuid.UUID(alloc["request_id"]),
                    warehouse_id=uuid.UUID(alloc["warehouse_id"]) if alloc.get("warehouse_id") else None,
                    item_id=uuid.UUID(alloc["item_id"]) if alloc.get("item_id") else None,
                    item_name=alloc["item_name"],
                    requested_quantity=alloc["requested_quantity"],
                    available_quantity=alloc["available_quantity"],
                    allocated_quantity=alloc["allocated_quantity"],
                    shortage_quantity=alloc["shortage_quantity"],
                    priority_score=alloc["priority_score"],
                    explanation=alloc["explanation"],
                    status="PROPOSED",
                    source_type=source_type,
                    simulation_id=simulation_id,
                )
            )

        # Persist proposed supplier orders
        for po in final_state.get("proposed_supplier_orders", []):
            code = f"PO-AI-{str(uuid.uuid4())[:6].upper()}"
            db.add(
                SupplierOrder(
                    order_code=code,
                    supplier_id=uuid.UUID(po["supplier_id"]),
                    item_id=uuid.UUID(po["item_id"]),
                    request_id=uuid.UUID(po["request_id"]),
                    quantity=po["quantity"],
                    status="PROPOSED",
                    notes="Proposed by AI Supplier Coordination Agent",
                    source_type=source_type,
                    simulation_id=simulation_id,
                )
            )

        # Create Human-in-the-Loop Approval Request
        approval = ApprovalRequest(
            run_id=run.id,
            approval_type="RELIEF_PLAN",
            title=f"AI Relief Plan Proposal ({len(final_state.get('proposed_allocations', []))} allocations)",
            summary=final_state.get("executive_summary", {}).get(
                "headline", "Multi-agent relief plan awaiting operator approval."
            ),
            proposed_payload={
                "allocations": final_state.get("proposed_allocations", []),
                "vehicle_assignments": final_state.get("vehicle_assignments", []),
                "route_recommendations": final_state.get("route_recommendations", []),
                "supplier_orders": final_state.get("proposed_supplier_orders", []),
            },
            status="PENDING",
            requested_by=triggered_by,
            source_type=source_type,
            simulation_id=simulation_id,
        )
        db.add(approval)
        await db.flush()

        run.status = "WAITING_FOR_APPROVAL"
        run.provider_used = final_state.get("provider_used", "RULE_BASED")
        run.model_used = final_state.get("model_used")
        run.completed_at = datetime.now(timezone.utc)
        run.output_summary = final_state.get("executive_summary", {})

        await record_audit(
            db,
            action="AI_WORKFLOW_COMPLETED",
            entity_type="ai_agent_run",
            entity_id=str(run.id),
            actor_id=triggered_by,
            details={"provider": run.provider_used, "approval_id": str(approval.id)},
        )
        await event_bus.publish(
            "APPROVAL_REQUESTED",
            {"run_id": str(run.id), "approval_id": str(approval.id)},
            db=db,
            notification_title="AI Relief Plan Ready for Approval",
            notification_message=approval.summary,
            severity="WARNING",
            source_type=source_type,
            link="/ai-agents",
        )
        await db.commit()

        return {
            "run_id": str(run.id),
            "approval_id": str(approval.id),
            "status": run.status,
            "provider_used": run.provider_used,
            "model_used": run.model_used,
            "executive_summary": run.output_summary,
            "agent_events": final_state.get("agent_outputs", []),
            "proposed_allocations": final_state.get("proposed_allocations", []),
            "vehicle_assignments": final_state.get("vehicle_assignments", []),
            "route_recommendations": final_state.get("route_recommendations", []),
            "proposed_supplier_orders": final_state.get("proposed_supplier_orders", []),
        }

    except Exception as exc:
        run.status = "FAILED"
        run.error_message = str(exc)
        run.completed_at = datetime.now(timezone.utc)
        await db.commit()
        raise
