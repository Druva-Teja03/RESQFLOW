import pytest


async def _login(client, email: str, password: str = "ResQFlow2026!") -> dict:
    res = await client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return res.json()


@pytest.mark.asyncio
async def test_health_endpoint(client):
    res = await client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "healthy"
    assert body["database"] == "ok"
    assert body["ai_provider"] == "rule_based_fallback"


@pytest.mark.asyncio
async def test_auth_and_rbac_enforcement(client):
    # Invalid login
    bad = await client.post(
        "/api/v1/auth/login",
        json={"email": "ops.manager@resqflow.org", "password": "wrong-password"},
    )
    assert bad.status_code == 401

    # Viewer login
    viewer = await _login(client, "viewer@resqflow.org")
    v_headers = {"Authorization": f"Bearer {viewer['access_token']}"}

    # Viewer cannot create disaster
    forbidden = await client.post(
        "/api/v1/disasters",
        headers=v_headers,
        json={
            "name": "Unauthorized Test",
            "category": "FLOOD",
            "location_name": "Test",
            "latitude": 12.9,
            "longitude": 77.5,
        },
    )
    assert forbidden.status_code == 403

    # Operations Manager login
    ops = await _login(client, "ops.manager@resqflow.org")
    o_headers = {"Authorization": f"Bearer {ops['access_token']}"}

    me = await client.get("/api/v1/auth/me", headers=o_headers)
    assert me.status_code == 200
    assert me.json()["role"] == "OPERATIONS_MANAGER"


@pytest.mark.asyncio
async def test_disaster_request_and_inventory_safeguards(client):
    ops = await _login(client, "ops.manager@resqflow.org")
    headers = {"Authorization": f"Bearer {ops['access_token']}"}

    # Dashboard overview
    dash = await client.get("/api/v1/dashboard/overview", headers=headers)
    assert dash.status_code == 200
    assert dash.json()["kpis"]["active_disasters"] >= 1

    # Create disaster
    dis_res = await client.post(
        "/api/v1/disasters",
        headers=headers,
        json={
            "name": "Mysuru Flash Flood Test",
            "category": "FLOOD",
            "location_name": "Mysuru, Karnataka",
            "latitude": 12.2958,
            "longitude": 76.6394,
            "severity": "HIGH",
            "estimated_affected_population": 4500,
        },
    )
    assert dis_res.status_code == 201
    disaster_id = dis_res.json()["id"]

    # Create emergency request
    req_res = await client.post(
        "/api/v1/emergency-requests",
        headers=headers,
        json={
            "disaster_id": disaster_id,
            "location_name": "Nanjangud Camp",
            "latitude": 12.12,
            "longitude": 76.68,
            "affected_population": 1500,
            "priority": "CRITICAL",
            "items": [
                {
                    "item_name": "Drinking Water (20L Jerrycan)",
                    "category": "DRINKING_WATER",
                    "unit": "liters",
                    "requested_quantity": 300,
                }
            ],
        },
    )
    assert req_res.status_code == 201

    # Inventory negative-stock safeguard
    inv_list = (await client.get("/api/v1/inventory", headers=headers)).json()
    sample = inv_list[0]
    neg_res = await client.post(
        "/api/v1/inventory/transactions",
        headers=headers,
        json={
            "warehouse_id": sample["warehouse_id"],
            "item_id": sample["item_id"],
            "transaction_type": "REMOVE",
            "quantity": sample["available_quantity"] + 999999,
        },
    )
    assert neg_res.status_code == 400


@pytest.mark.asyncio
async def test_route_risk_and_multi_agent_workflow_with_approval(client):
    ops = await _login(client, "ops.manager@resqflow.org")
    headers = {"Authorization": f"Bearer {ops['access_token']}"}

    # Route recommendation
    route_res = await client.post(
        "/api/v1/route-planning/recommend",
        headers=headers,
        json={
            "origin_lat": 12.9565,
            "origin_lon": 74.8125,
            "origin_name": "Mangaluru Depot",
            "destination_lat": 12.3869,
            "destination_lon": 75.5292,
            "destination_name": "Bhagamandala",
        },
    )
    assert route_res.status_code == 200
    assert route_res.json()["risk_status"] in ("SAFE_AS_REPORTED", "CAUTION", "BLOCKED", "UNKNOWN")

    # Trigger 9-agent LangGraph workflow
    wf_res = await client.post("/api/v1/ai/workflows/relief-response", headers=headers, json={})
    assert wf_res.status_code == 200
    wf_data = wf_res.json()
    assert wf_data["provider_used"] == "RULE_BASED"
    assert wf_data["status"] == "WAITING_FOR_APPROVAL"
    assert len(wf_data["agent_events"]) == 9

    # Human approval
    approval_id = wf_data["approval_id"]
    app_res = await client.post(
        f"/api/v1/approvals/{approval_id}/approve",
        headers=headers,
        json={"decision_notes": "Pytest operator approval"},
    )
    assert app_res.status_code == 200
    assert app_res.json()["status"] == "APPROVED"


@pytest.mark.asyncio
async def test_simulation_lifecycle_and_reset_isolation(client):
    ops = await _login(client, "ops.manager@resqflow.org")
    headers = {"Authorization": f"Bearer {ops['access_token']}"}

    real_disasters_before = len(
        (await client.get("/api/v1/disasters?source_type=REAL", headers=headers)).json()
    )

    sims = (await client.get("/api/v1/simulations", headers=headers)).json()
    assert len(sims) >= 5
    sim_id = sims[0]["id"]

    # Start simulation
    start_res = await client.post(f"/api/v1/simulations/{sim_id}/start", headers=headers)
    assert start_res.status_code == 200
    assert start_res.json()["status"] == "RUNNING"

    # Inject road closure & recalculate
    hazard_res = await client.post(
        f"/api/v1/simulations/{sim_id}/inject-road-closure",
        headers=headers,
        json={},
    )
    assert hazard_res.status_code == 200

    # Reset simulation and verify REAL disasters untouched
    reset_res = await client.post(f"/api/v1/simulations/{sim_id}/reset", headers=headers)
    assert reset_res.status_code == 200
    assert reset_res.json()["status"] == "READY"

    real_disasters_after = len(
        (await client.get("/api/v1/disasters?source_type=REAL", headers=headers)).json()
    )
    assert real_disasters_after == real_disasters_before
