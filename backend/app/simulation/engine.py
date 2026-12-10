import random
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.agents.workflow import execute_relief_workflow
from app.db.base import make_wkt_point
from app.events.bus import event_bus
from app.integrations.maps import compute_route_with_risk
from app.models import (
    AffectedLocation,
    AIAgentRun,
    ApprovalRequest,
    Delivery,
    Disaster,
    EmergencyRequest,
    ReliefAllocation,
    RequestItem,
    Route,
    RouteHazard,
    Simulation,
    SimulationEvent,
    SupplierOrder,
    Vehicle,
)

VILLAGE_PREFIXES = [
    "Gokak",
    "Athani",
    "Jamkhandi",
    "Mudhol",
    "Raibag",
    "Chikkodi",
    "Bilagi",
    "Badami",
]


async def start_simulation(
    db: AsyncSession,
    sim: Simulation,
    triggered_by: Optional[uuid.UUID] = None,
) -> Dict[str, Any]:
    """Deterministically generate simulated disaster, affected locations, requests, road closure, and trigger AI workflow."""
    if sim.status == "RUNNING":
        return {"simulation_id": str(sim.id), "status": sim.status, "message": "Simulation already running."}

    # Reset any previous run of this simulation first so it's cleanly repeatable
    await reset_simulation(db, sim)

    rng = random.Random(sim.random_seed)
    cfg = sim.config or {}
    now = datetime.now(timezone.utc)

    base_lat = float(cfg.get("latitude", 16.1691))
    base_lon = float(cfg.get("longitude", 75.6615))
    severity = str(cfg.get("severity", "CRITICAL")).upper()
    category = str(cfg.get("category", "FLOOD")).upper()
    villages_count = int(cfg.get("affected_villages_count", 4))
    total_pop = int(cfg.get("estimated_affected_population", 35000))

    # 1. Create Simulated Disaster
    disaster = Disaster(
        code=f"SIM-{now.strftime('%H%M%S')}-{str(sim.id)[:4].upper()}",
        name=cfg.get("disaster_name", sim.name),
        category=category,
        description=f"[SIMULATED] {sim.scenario_type} scenario (seed={sim.random_seed}).",
        location_name=cfg.get("location_name", "Karnataka Simulation Basin"),
        latitude=base_lat,
        longitude=base_lon,
        geom=make_wkt_point(base_lat, base_lon),
        severity=severity,
        affected_radius_km=float(cfg.get("affected_radius_km", 35.0)),
        estimated_affected_population=total_pop,
        started_at=now,
        data_source="RESQFLOW_SIMULATION_ENGINE",
        source_classification="SIMULATED",
        status="ACTIVE",
        source_type="SIMULATED",
        simulation_id=sim.id,
    )
    db.add(disaster)
    await db.flush()

    sim.disaster_id = disaster.id
    sim.status = "RUNNING"
    sim.started_at = now

    # 2. Generate Affected Locations & Emergency Requests
    created_requests: List[EmergencyRequest] = []
    for idx in range(villages_count):
        v_lat = round(base_lat + rng.uniform(-0.28, 0.28), 5)
        v_lon = round(base_lon + rng.uniform(-0.28, 0.28), 5)
        v_pop = int((total_pop / max(1, villages_count)) * rng.uniform(0.75, 1.25))
        v_name = f"{VILLAGE_PREFIXES[idx % len(VILLAGE_PREFIXES)]} Relief Sector {idx + 1}"

        loc = AffectedLocation(
            disaster_id=disaster.id,
            name=v_name,
            location_type="VILLAGE",
            district="Simulated Zone",
            latitude=v_lat,
            longitude=v_lon,
            geom=make_wkt_point(v_lat, v_lon),
            estimated_population=v_pop,
            severity="CRITICAL" if idx < 2 else "HIGH",
            accessibility_status="ISOLATED" if idx == 0 else "CAUTION",
            source_type="SIMULATED",
            simulation_id=sim.id,
        )
        db.add(loc)
        await db.flush()

        prio = "CRITICAL" if idx < 2 else "HIGH"
        req = EmergencyRequest(
            request_code=f"SIM-REQ-{idx + 1}-{str(sim.id)[:4].upper()}",
            requester_name="Simulated Field Sensor",
            disaster_id=disaster.id,
            affected_location_id=loc.id,
            category="WATER_AND_FOOD",
            location_name=v_name,
            latitude=v_lat,
            longitude=v_lon,
            geom=make_wkt_point(v_lat, v_lon),
            affected_population=v_pop,
            priority=prio,
            description=f"[SIMULATED] Urgent relief demand for {v_pop} people in {v_name}.",
            status="APPROVED",
            status_history=[{"status": "APPROVED", "at": now.isoformat(), "note": "Auto-validated in simulation"}],
            source_type="SIMULATED",
            simulation_id=sim.id,
        )
        db.add(req)
        await db.flush()
        created_requests.append(req)

        # Critical water & food needs
        db.add_all(
            [
                RequestItem(
                    request_id=req.id,
                    item_name="Drinking Water (20L Jerrycan)",
                    category="DRINKING_WATER",
                    unit="liters",
                    requested_quantity=round(v_pop * 0.15, 0),
                ),
                RequestItem(
                    request_id=req.id,
                    item_name="Emergency Family Food Ration (7-Day)",
                    category="FOOD",
                    unit="kits",
                    requested_quantity=round(v_pop * 0.05, 0),
                ),
            ]
        )

    # 3. Create Initial Simulated Road Closure
    closure_lat = float(cfg.get("road_closure_lat", base_lat - 0.12))
    closure_lon = float(cfg.get("road_closure_lon", base_lon - 0.12))
    hazard = RouteHazard(
        title=f"[SIMULATED] Flooded Highway Bridge ({sim.name[:24]})",
        hazard_type="ROAD_CLOSURE",
        severity="CRITICAL",
        latitude=closure_lat,
        longitude=closure_lon,
        geom=make_wkt_point(closure_lat, closure_lon),
        radius_km=4.5,
        status="ACTIVE",
        description="Simulated road closure generated by disaster scenario.",
        source_type="SIMULATED",
        simulation_id=sim.id,
    )
    db.add(hazard)

    db.add(
        SimulationEvent(
            simulation_id=sim.id,
            event_type="SCENARIO_STARTED",
            title=f"Started {sim.name}",
            payload={
                "disaster_id": str(disaster.id),
                "villages_generated": villages_count,
                "requests_generated": len(created_requests),
            },
        )
    )
    await db.commit()

    # 4. Trigger Multi-Agent AI Workflow on this simulated disaster
    workflow_result = await execute_relief_workflow(
        db=db,
        triggered_by=triggered_by,
        disaster_id=disaster.id,
        simulation_id=sim.id,
        source_type="SIMULATED",
    )

    await event_bus.publish(
        "SIMULATION_STARTED",
        {"simulation_id": str(sim.id), "disaster_id": str(disaster.id)},
        db=db,
        notification_title=f"Simulation Started: {sim.name}",
        notification_message=f"Generated {villages_count} affected zones and AI relief plan.",
        severity="INFO",
        source_type="SIMULATED",
        link="/simulations",
    )
    await db.commit()

    return {
        "simulation_id": str(sim.id),
        "status": sim.status,
        "disaster_id": str(disaster.id),
        "workflow": workflow_result,
    }


async def advance_simulation_tick(db: AsyncSession, sim: Simulation) -> Dict[str, Any]:
    """Advance simulated in-transit vehicles along their routes deterministically."""
    if sim.status != "RUNNING":
        return {"simulation_id": str(sim.id), "status": sim.status, "updated_deliveries": 0}

    deliveries = (
        await db.execute(
            select(Delivery)
            .options(selectinload(Delivery.vehicle), selectinload(Delivery.route))
            .where(
                Delivery.simulation_id == sim.id,
                Delivery.status.in_(["ASSIGNED", "IN_TRANSIT", "DELAYED"]),
            )
        )
    ).scalars().all()

    now = datetime.now(timezone.utc)
    step_pct = 25.0 * float(sim.speed_multiplier or 1.0)
    updated = 0
    completed = 0

    for d in deliveries:
        new_pct = min(100.0, d.progress_pct + step_pct)
        d.progress_pct = new_pct
        updated += 1

        # Move vehicle along route waypoints
        if d.vehicle and d.route and d.route.waypoints:
            wps = d.route.waypoints
            wp_idx = min(len(wps) - 1, int((new_pct / 100.0) * (len(wps) - 1)))
            d.vehicle.latitude = wps[wp_idx]["lat"]
            d.vehicle.longitude = wps[wp_idx]["lon"]
            d.vehicle.geom = make_wkt_point(d.vehicle.latitude, d.vehicle.longitude)
            d.vehicle.gps_source = "SIMULATED"
            d.vehicle.last_gps_update = now

        if new_pct >= 100.0:
            d.status = "DELIVERED"
            d.actual_arrival_at = now
            completed += 1
            if d.vehicle:
                d.vehicle.availability = "AVAILABLE"
            hist = list(d.tracking_history or [])
            hist.append({"status": "DELIVERED", "at": now.isoformat(), "note": "Simulated delivery completed"})
            d.tracking_history = hist

    if updated > 0:
        db.add(
            SimulationEvent(
                simulation_id=sim.id,
                event_type="SIMULATION_TICK",
                title=f"Advanced {updated} deliveries ({completed} completed)",
                payload={"updated": updated, "completed": completed},
            )
        )
    await db.commit()
    return {
        "simulation_id": str(sim.id),
        "updated_deliveries": updated,
        "completed_deliveries": completed,
    }


async def inject_road_closure_and_recalculate(
    db: AsyncSession,
    sim: Simulation,
    lat: Optional[float] = None,
    lon: Optional[float] = None,
    title: Optional[str] = None,
) -> Dict[str, Any]:
    """Add a simulated road closure hazard and recalculate active simulated routes."""
    cfg = sim.config or {}
    h_lat = lat if lat is not None else float(cfg.get("latitude", 16.16)) + 0.05
    h_lon = lon if lon is not None else float(cfg.get("longitude", 75.66)) + 0.05
    hazard = RouteHazard(
        title=title or "[SIMULATED] Dynamic Flash-Flood Road Closure",
        hazard_type="ROAD_CLOSURE",
        severity="CRITICAL",
        latitude=h_lat,
        longitude=h_lon,
        geom=make_wkt_point(h_lat, h_lon),
        radius_km=5.0,
        status="ACTIVE",
        description="Dynamically injected road closure during simulation.",
        source_type="SIMULATED",
        simulation_id=sim.id,
    )
    db.add(hazard)
    await db.flush()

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
    dis_dicts = [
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

    sim_routes = (
        await db.execute(select(Route).where(Route.simulation_id == sim.id))
    ).scalars().all()
    recalculated = 0
    for r in sim_routes:
        new_calc = await compute_route_with_risk(
            origin_lat=r.origin_lat,
            origin_lon=r.origin_lon,
            origin_name=r.origin_name,
            dest_lat=r.destination_lat,
            dest_lon=r.destination_lon,
            dest_name=r.destination_name,
            hazards=hazard_dicts,
            disasters=dis_dicts,
        )
        r.risk_status = new_calc["risk_status"]
        r.risk_score = new_calc["risk_score"]
        r.hazards_detected = new_calc["hazards_detected"]
        if new_calc.get("alternative_route"):
            r.waypoints = new_calc["alternative_route"]["waypoints"]
            r.distance_km = new_calc["alternative_route"]["distance_km"]
            r.estimated_duration_min = new_calc["alternative_route"]["estimated_duration_min"]
        recalculated += 1

    db.add(
        SimulationEvent(
            simulation_id=sim.id,
            event_type="ROAD_CLOSURE_INJECTED",
            title=hazard.title,
            payload={"recalculated_routes": recalculated},
        )
    )
    await event_bus.publish(
        "ROUTE_UPDATED",
        {"simulation_id": str(sim.id), "recalculated_routes": recalculated},
        db=db,
        notification_title="Road Closure & Route Recalculation",
        notification_message=f"{hazard.title} added; {recalculated} routes recalculated.",
        severity="WARNING",
        source_type="SIMULATED",
        link="/operations",
    )
    await db.commit()
    return {"hazard_id": str(hazard.id), "recalculated_routes": recalculated}


async def reset_simulation(db: AsyncSession, sim: Simulation) -> None:
    """Safely delete ONLY records created by this simulation (source_type='SIMULATED' & simulation_id=sim.id)."""
    # Free vehicles that were assigned to simulated deliveries
    sim_deliveries = (
        await db.execute(select(Delivery).where(Delivery.simulation_id == sim.id))
    ).scalars().all()
    for d in sim_deliveries:
        if d.vehicle_id:
            v = (await db.execute(select(Vehicle).where(Vehicle.id == d.vehicle_id))).scalar_one_or_none()
            if v:
                v.availability = "AVAILABLE"
                v.destination_name = None
                v.destination_lat = None
                v.destination_lon = None

    for model in (
        ApprovalRequest,
        ReliefAllocation,
        SupplierOrder,
        Delivery,
        Route,
        RouteHazard,
        EmergencyRequest,
        AffectedLocation,
        Disaster,
        AIAgentRun,
        SimulationEvent,
    ):
        if hasattr(model, "simulation_id"):
            await db.execute(delete(model).where(model.simulation_id == sim.id))

    sim.status = "READY"
    sim.disaster_id = None
    sim.started_at = None
    sim.completed_at = None
    await db.commit()
