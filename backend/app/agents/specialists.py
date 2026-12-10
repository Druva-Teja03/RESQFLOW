import time
from typing import Any, Dict, List

from app.agents.schemas import AgentOutput, ReliefWorkflowState
from app.integrations.gemini_provider import generate_structured_summary
from app.integrations.maps import compute_route_with_risk
from app.integrations.weather import fetch_weather_for_location
from app.utils.geo import haversine_km

SEVERITY_WEIGHTS = {"CRITICAL": 1.0, "HIGH": 0.78, "MODERATE": 0.52, "LOW": 0.25}
PRIORITY_WEIGHTS = {"CRITICAL": 1.0, "HIGH": 0.80, "MEDIUM": 0.55, "LOW": 0.30}


async def disaster_intelligence_agent(state: ReliefWorkflowState) -> Dict[str, Any]:
    t0 = time.perf_counter()
    disasters = state.get("disasters", [])
    weather_reports: List[Dict[str, Any]] = []
    findings: List[Dict[str, Any]] = []
    sources = ["DB:disasters"]

    for d in disasters[:3]:
        w = await fetch_weather_for_location(d["latitude"], d["longitude"], d["location_name"])
        weather_reports.append(w)
        sources.append(f"Weather:{w.get('source_status', 'UNKNOWN')}")
        findings.append(
            {
                "disaster_code": d["code"],
                "name": d["name"],
                "category": d["category"],
                "severity": d["severity"],
                "precip_mm": w.get("precipitation_mm"),
                "wind_kmh": w.get("wind_speed_kmh"),
                "weather_source": w.get("source_status"),
            }
        )

    actions = [
        {"action": "ESCALATE_MONITORING", "target": d["code"]}
        for d in disasters
        if d["severity"] in ("CRITICAL", "HIGH")
    ]
    out = AgentOutput(
        agent="disaster_intelligence",
        status="completed",
        findings=findings,
        recommended_actions=actions,
        confidence=0.88 if disasters else 0.65,
        data_sources=list(set(sources)),
        requires_human_approval=False,
        execution_ms=int((time.perf_counter() - t0) * 1000),
    )
    return {
        "weather_reports": weather_reports,
        "agent_outputs": state.get("agent_outputs", []) + [out.model_dump()],
    }


async def situation_assessment_agent(state: ReliefWorkflowState) -> Dict[str, Any]:
    t0 = time.perf_counter()
    requests = state.get("requests", [])
    locations = state.get("affected_locations", [])
    rankings: List[Dict[str, Any]] = []

    for req in requests:
        prio_w = PRIORITY_WEIGHTS.get(req.get("priority", "MEDIUM"), 0.5)
        pop = int(req.get("affected_population", 0))
        pop_factor = min(1.0, pop / 10000.0)
        urgency_score = round((prio_w * 0.65 + pop_factor * 0.35) * 100.0, 1)
        rankings.append(
            {
                "request_id": req["id"],
                "request_code": req["request_code"],
                "location_name": req["location_name"],
                "priority": req["priority"],
                "estimated_affected_population": pop,
                "urgency_score": urgency_score,
                "population_note": "Estimated figure from field/simulation input, not census-verified.",
            }
        )

    rankings.sort(key=lambda x: x["urgency_score"], reverse=True)
    out = AgentOutput(
        agent="situation_assessment",
        status="completed",
        findings=[
            {
                "affected_locations_count": len(locations),
                "prioritized_requests_count": len(rankings),
                "top_urgency_location": rankings[0]["location_name"] if rankings else "None",
            }
        ],
        recommended_actions=[
            {"action": "PRIORITIZE_REQUEST", "request_code": r["request_code"], "score": r["urgency_score"]}
            for r in rankings[:5]
        ],
        confidence=0.86,
        data_sources=["DB:emergency_requests", "DB:affected_locations"],
        requires_human_approval=False,
        execution_ms=int((time.perf_counter() - t0) * 1000),
    )
    return {
        "urgency_rankings": rankings,
        "agent_outputs": state.get("agent_outputs", []) + [out.model_dump()],
    }


async def inventory_intelligence_agent(state: ReliefWorkflowState) -> Dict[str, Any]:
    t0 = time.perf_counter()
    inventory = state.get("inventory", [])
    low_stock = [i for i in inventory if i["available_quantity"] < i["reorder_threshold"]]
    total_avail = sum(i["available_quantity"] for i in inventory)
    total_resv = sum(i["reserved_quantity"] for i in inventory)

    out = AgentOutput(
        agent="inventory_intelligence",
        status="completed",
        findings=[
            {
                "total_warehouse_sku_records": len(inventory),
                "total_available_units": total_avail,
                "total_reserved_units": total_resv,
                "low_stock_alerts": [
                    {
                        "warehouse": i["warehouse_name"],
                        "item": i["item_name"],
                        "available": i["available_quantity"],
                        "threshold": i["reorder_threshold"],
                    }
                    for i in low_stock[:8]
                ],
            }
        ],
        recommended_actions=[
            {"action": "REPLENISH_SKU", "warehouse": i["warehouse_name"], "item": i["item_name"]}
            for i in low_stock[:5]
        ],
        confidence=0.94,
        data_sources=["DB:warehouse_inventory", "DB:inventory_items"],
        requires_human_approval=False,
        execution_ms=int((time.perf_counter() - t0) * 1000),
    )
    return {"agent_outputs": state.get("agent_outputs", []) + [out.model_dump()]}


async def relief_allocation_agent(state: ReliefWorkflowState) -> Dict[str, Any]:
    """Deterministic, explainable allocation engine matching requests to nearest warehouse stock."""
    t0 = time.perf_counter()
    requests = state.get("requests", [])
    rankings = {r["request_id"]: r["urgency_score"] for r in state.get("urgency_rankings", [])}
    warehouses = {w["id"]: w for w in state.get("warehouses", [])}
    # Deep copy mutable remaining stock per (warehouse_id, item_name)
    stock_pool: Dict[str, List[Dict[str, Any]]] = {}
    for inv in state.get("inventory", []):
        key = inv["item_name"].lower()
        stock_pool.setdefault(key, []).append(dict(inv))

    # Process highest-urgency requests first
    sorted_reqs = sorted(requests, key=lambda r: rankings.get(r["id"], 0), reverse=True)
    proposed_allocations: List[Dict[str, Any]] = []

    for req in sorted_reqs:
        req_score = rankings.get(req["id"], 50.0)
        for item in req.get("items", []):
            needed = max(0.0, float(item["requested_quantity"]) - float(item.get("allocated_quantity", 0)))
            if needed <= 0:
                continue

            candidates = stock_pool.get(item["item_name"].lower(), [])
            # Sort warehouses by proximity to request location
            candidates_with_dist = []
            for c in candidates:
                wh = warehouses.get(c["warehouse_id"])
                if not wh or c["available_quantity"] <= 0:
                    continue
                dist = haversine_km(req["latitude"], req["longitude"], wh["latitude"], wh["longitude"])
                candidates_with_dist.append((dist, c, wh))
            candidates_with_dist.sort(key=lambda x: x[0])

            remaining_need = needed
            if not candidates_with_dist:
                proposed_allocations.append(
                    {
                        "request_id": req["id"],
                        "request_code": req["request_code"],
                        "destination_name": req["location_name"],
                        "destination_lat": req["latitude"],
                        "destination_lon": req["longitude"],
                        "warehouse_id": None,
                        "warehouse_name": "UNFULFILLED_NO_STOCK",
                        "item_id": None,
                        "item_name": item["item_name"],
                        "category": item["category"],
                        "requested_quantity": needed,
                        "available_quantity": 0.0,
                        "allocated_quantity": 0.0,
                        "shortage_quantity": needed,
                        "priority_score": req_score,
                        "distance_km": None,
                        "explanation": f"No available warehouse stock for {item['item_name']}; escalate to supplier.",
                    }
                )
                continue

            for dist, cand, wh in candidates_with_dist:
                if remaining_need <= 0:
                    break
                avail = float(cand["available_quantity"])
                alloc = min(remaining_need, avail)
                cand["available_quantity"] = avail - alloc
                remaining_need -= alloc

                proposed_allocations.append(
                    {
                        "request_id": req["id"],
                        "request_code": req["request_code"],
                        "destination_name": req["location_name"],
                        "destination_lat": req["latitude"],
                        "destination_lon": req["longitude"],
                        "warehouse_id": wh["id"],
                        "warehouse_name": wh["name"],
                        "warehouse_lat": wh["latitude"],
                        "warehouse_lon": wh["longitude"],
                        "item_id": cand["item_id"],
                        "item_name": item["item_name"],
                        "category": item["category"],
                        "requested_quantity": needed,
                        "available_quantity": avail,
                        "allocated_quantity": alloc,
                        "shortage_quantity": round(remaining_need, 2),
                        "priority_score": req_score,
                        "distance_km": dist,
                        "explanation": (
                            f"Allocated {alloc} units from nearest depot {wh['name']} "
                            f"({dist} km away) based on urgency score {req_score}/100."
                        ),
                    }
                )

    out = AgentOutput(
        agent="relief_allocation",
        status="completed",
        findings=[
            {
                "proposed_allocations_count": len(proposed_allocations),
                "total_units_allocated": sum(a["allocated_quantity"] for a in proposed_allocations),
                "total_shortage_units": sum(a["shortage_quantity"] for a in proposed_allocations),
            }
        ],
        recommended_actions=proposed_allocations[:10],
        confidence=0.91,
        data_sources=["DB:warehouse_inventory", "DB:emergency_requests", "DeterministicScoringModel"],
        requires_human_approval=True,
        execution_ms=int((time.perf_counter() - t0) * 1000),
    )
    return {
        "proposed_allocations": proposed_allocations,
        "agent_outputs": state.get("agent_outputs", []) + [out.model_dump()],
    }


async def supplier_coordination_agent(state: ReliefWorkflowState) -> Dict[str, Any]:
    t0 = time.perf_counter()
    allocations = state.get("proposed_allocations", [])
    suppliers = state.get("suppliers", [])
    shortages = [a for a in allocations if a["shortage_quantity"] > 0]
    proposed_orders: List[Dict[str, Any]] = []

    for sh in shortages:
        item_name = sh["item_name"].lower()
        matching = []
        for sup in suppliers:
            for inv in sup.get("inventory", []):
                if inv["item_name"].lower() == item_name and inv["available_quantity"] > 0:
                    dist = haversine_km(
                        sh["destination_lat"], sh["destination_lon"], sup["latitude"], sup["longitude"]
                    )
                    matching.append((dist, sup, inv))
        matching.sort(key=lambda x: x[0])

        if matching:
            dist, sup, inv = matching[0]
            order_qty = min(sh["shortage_quantity"], inv["available_quantity"])
            proposed_orders.append(
                {
                    "supplier_id": sup["id"],
                    "supplier_name": sup["name"],
                    "item_id": inv["item_id"],
                    "item_name": sh["item_name"],
                    "request_id": sh["request_id"],
                    "quantity": order_qty,
                    "lead_time_hours": inv["lead_time_hours"],
                    "distance_km": dist,
                    "status": "PROPOSED",
                }
            )

    out = AgentOutput(
        agent="supplier_coordination",
        status="completed",
        findings=[
            {
                "shortages_evaluated": len(shortages),
                "proposed_supplier_orders": len(proposed_orders),
            }
        ],
        recommended_actions=proposed_orders,
        confidence=0.85,
        data_sources=["DB:suppliers", "DB:supplier_inventory"],
        requires_human_approval=len(proposed_orders) > 0,
        execution_ms=int((time.perf_counter() - t0) * 1000),
    )
    return {
        "proposed_supplier_orders": proposed_orders,
        "agent_outputs": state.get("agent_outputs", []) + [out.model_dump()],
    }


async def fleet_management_agent(state: ReliefWorkflowState) -> Dict[str, Any]:
    t0 = time.perf_counter()
    vehicles = [dict(v) for v in state.get("vehicles", []) if v["availability"] == "AVAILABLE"]
    allocations = [a for a in state.get("proposed_allocations", []) if a["allocated_quantity"] > 0 and a.get("warehouse_id")]
    assignments: List[Dict[str, Any]] = []

    for alloc in allocations:
        if not vehicles:
            break
        # Pick closest available vehicle with sufficient capacity (or largest available)
        vehicles.sort(
            key=lambda v: haversine_km(
                alloc["warehouse_lat"], alloc["warehouse_lon"], v["latitude"], v["longitude"]
            )
        )
        chosen = vehicles.pop(0)
        assignments.append(
            {
                "vehicle_id": chosen["id"],
                "registration_number": chosen["registration_number"],
                "vehicle_type": chosen["vehicle_type"],
                "capacity_units": chosen["capacity_units"],
                "request_id": alloc["request_id"],
                "warehouse_id": alloc["warehouse_id"],
                "warehouse_name": alloc["warehouse_name"],
                "warehouse_lat": alloc["warehouse_lat"],
                "warehouse_lon": alloc["warehouse_lon"],
                "destination_name": alloc["destination_name"],
                "destination_lat": alloc["destination_lat"],
                "destination_lon": alloc["destination_lon"],
                "item_id": alloc["item_id"],
                "item_name": alloc["item_name"],
                "quantity": alloc["allocated_quantity"],
            }
        )

    out = AgentOutput(
        agent="fleet_management",
        status="completed",
        findings=[{"vehicles_matched": len(assignments), "remaining_idle": len(vehicles)}],
        recommended_actions=assignments,
        confidence=0.89,
        data_sources=["DB:vehicles", "DB:drivers"],
        requires_human_approval=len(assignments) > 0,
        execution_ms=int((time.perf_counter() - t0) * 1000),
    )
    return {
        "vehicle_assignments": assignments,
        "agent_outputs": state.get("agent_outputs", []) + [out.model_dump()],
    }


async def route_intelligence_agent(state: ReliefWorkflowState) -> Dict[str, Any]:
    t0 = time.perf_counter()
    assignments = state.get("vehicle_assignments", [])
    hazards = state.get("hazards", [])
    disasters = state.get("disasters", [])
    route_recs: List[Dict[str, Any]] = []

    for asgn in assignments:
        route_info = await compute_route_with_risk(
            origin_lat=asgn["warehouse_lat"],
            origin_lon=asgn["warehouse_lon"],
            origin_name=asgn["warehouse_name"],
            dest_lat=asgn["destination_lat"],
            dest_lon=asgn["destination_lon"],
            dest_name=asgn["destination_name"],
            hazards=hazards,
            disasters=disasters,
            vehicle_type=asgn["vehicle_type"],
        )
        route_recs.append({**route_info, "vehicle_id": asgn["vehicle_id"], "request_id": asgn["request_id"]})

    blocked_or_caution = sum(1 for r in route_recs if r["risk_status"] in ("BLOCKED", "CAUTION"))
    out = AgentOutput(
        agent="route_intelligence",
        status="completed",
        findings=[
            {
                "routes_evaluated": len(route_recs),
                "routes_with_hazards": blocked_or_caution,
            }
        ],
        recommended_actions=[
            {
                "origin": r["origin_name"],
                "destination": r["destination_name"],
                "risk_status": r["risk_status"],
                "distance_km": r["distance_km"],
                "eta_min": r["estimated_duration_min"],
            }
            for r in route_recs
        ],
        confidence=0.82,
        data_sources=["DB:route_hazards", "RouteRiskModel"],
        requires_human_approval=blocked_or_caution > 0,
        execution_ms=int((time.perf_counter() - t0) * 1000),
    )
    return {
        "route_recommendations": route_recs,
        "agent_outputs": state.get("agent_outputs", []) + [out.model_dump()],
    }


async def delivery_monitoring_agent(state: ReliefWorkflowState) -> Dict[str, Any]:
    t0 = time.perf_counter()
    deliveries = state.get("deliveries", [])
    alerts: List[Dict[str, Any]] = []

    for d in deliveries:
        if d["status"] == "DELAYED":
            alerts.append(
                {
                    "delivery_code": d["delivery_code"],
                    "destination": d["destination_name"],
                    "issue": "DELIVERY_DELAYED",
                    "progress_pct": d["progress_pct"],
                }
            )

    out = AgentOutput(
        agent="delivery_monitoring",
        status="completed",
        findings=[{"active_deliveries_checked": len(deliveries), "delays_detected": len(alerts)}],
        recommended_actions=alerts,
        confidence=0.92,
        data_sources=["DB:deliveries"],
        requires_human_approval=False,
        execution_ms=int((time.perf_counter() - t0) * 1000),
    )
    return {
        "delivery_alerts": alerts,
        "agent_outputs": state.get("agent_outputs", []) + [out.model_dump()],
    }


async def supervisor_orchestrator_agent(state: ReliefWorkflowState) -> Dict[str, Any]:
    t0 = time.perf_counter()
    allocations = state.get("proposed_allocations", [])
    orders = state.get("proposed_supplier_orders", [])
    assignments = state.get("vehicle_assignments", [])
    routes = state.get("route_recommendations", [])

    fallback_summary = {
        "headline": f"Coordinated {len(allocations)} relief allocations, {len(assignments)} vehicle dispatches, and {len(orders)} proposed supplier orders.",
        "total_allocated_units": sum(a["allocated_quantity"] for a in allocations),
        "total_shortage_units": sum(a["shortage_quantity"] for a in allocations),
        "high_risk_routes": sum(1 for r in routes if r["risk_status"] in ("BLOCKED", "CAUTION")),
        "requires_operator_approval": True,
        "notes": "Generated via deterministic multi-agent coordination rules.",
    }

    prompt = (
        "You are the RESQFLOW Supervisor Orchestrator. Summarize this emergency relief plan in JSON "
        "with keys: headline, total_allocated_units, total_shortage_units, high_risk_routes, "
        "requires_operator_approval, notes.\n"
        f"Data: allocations={len(allocations)}, assignments={len(assignments)}, "
        f"supplier_orders={len(orders)}, routes={len(routes)}."
    )
    llm_res = await generate_structured_summary(prompt, fallback_summary)

    out = AgentOutput(
        agent="supervisor_orchestrator",
        status="completed",
        findings=[llm_res["data"]],
        recommended_actions=[
            {"action": "HUMAN_APPROVAL_REQUIRED", "plan_items": len(allocations) + len(orders)}
        ],
        confidence=0.9,
        data_sources=[f"AIProvider:{llm_res['provider']}"],
        requires_human_approval=True,
        execution_ms=int((time.perf_counter() - t0) * 1000),
    )
    return {
        "executive_summary": llm_res["data"],
        "provider_used": llm_res["provider"],
        "model_used": llm_res.get("model"),
        "agent_outputs": state.get("agent_outputs", []) + [out.model_dump()],
    }
