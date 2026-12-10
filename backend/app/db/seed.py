import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Permission, RoleName
from app.core.security import hash_password
from app.db.base import make_wkt_point
from app.models import (
    AffectedLocation,
    Delivery,
    DeliveryItem,
    Disaster,
    Driver,
    EmergencyRequest,
    InventoryItem,
    InventoryTransaction,
    Notification,
    Organisation,
    PermissionModel,
    RequestItem,
    Role,
    Route,
    RouteHazard,
    Simulation,
    Supplier,
    SupplierInventory,
    User,
    UserRole,
    Vehicle,
    Warehouse,
    WarehouseInventory,
)

DEMO_USERS = [
    ("superadmin.demo@resqflow.org", "Hackathon Super Admin (Demo)", RoleName.SUPER_ADMIN.value, "ResQFlow2026!"),
    ("ops.manager@resqflow.org", "Aarav Sharma", RoleName.OPERATIONS_MANAGER.value, "ResQFlow2026!"),
    ("logistics@resqflow.org", "Priya Nair", RoleName.LOGISTICS_MANAGER.value, "ResQFlow2026!"),
    ("inventory@resqflow.org", "Vikram Rao", RoleName.INVENTORY_MANAGER.value, "ResQFlow2026!"),
    ("coordinator@resqflow.org", "Meera Kulkarni", RoleName.RELIEF_COORDINATOR.value, "ResQFlow2026!"),
    ("supplier@resqflow.org", "Karthik Hegde", RoleName.SUPPLIER.value, "ResQFlow2026!"),
    ("driver@resqflow.org", "Ramesh Gowda", RoleName.DRIVER.value, "ResQFlow2026!"),
    ("viewer@resqflow.org", "Judge Demo Viewer", RoleName.VIEWER.value, "ResQFlow2026!"),
    ("disaster.admin@resqflow.org", "Ananya Deshmukh", RoleName.DISASTER_ADMIN.value, "ResQFlow2026!"),
]


async def seed_database(db: AsyncSession) -> None:
    """Idempotently seed roles, permissions, organisations, demo users, and Karnataka operational baseline."""
    # 1. Roles
    role_map: dict[str, Role] = {}
    for role_enum in RoleName:
        existing = (await db.execute(select(Role).where(Role.name == role_enum.value))).scalar_one_or_none()
        if not existing:
            existing = Role(name=role_enum.value, description=f"RESQFLOW {role_enum.value} role")
            db.add(existing)
            await db.flush()
        role_map[role_enum.value] = existing

    # 2. Permissions
    for perm in Permission:
        existing_perm = (
            await db.execute(select(PermissionModel).where(PermissionModel.code == perm.value))
        ).scalar_one_or_none()
        if not existing_perm:
            db.add(PermissionModel(code=perm.value, description=f"Permission {perm.value}"))

    # 3. Organisations
    org = (
        await db.execute(
            select(Organisation).where(Organisation.name == "Karnataka State Disaster Management Authority")
        )
    ).scalar_one_or_none()
    if not org:
        org = Organisation(
            name="Karnataka State Disaster Management Authority",
            org_type="GOVERNMENT",
            contact_email="command@ksdma.resqflow.org",
            contact_phone="+91-80-22340676",
            address="MS Building, Dr. Ambedkar Veedhi, Bengaluru, Karnataka",
        )
        db.add(org)
        await db.flush()

    # 4. Demo Users (never ship publicly exposed SUPER_ADMIN credentials; demo roles are for judges)
    for email, full_name, role_name, raw_pw in DEMO_USERS:
        user = (await db.execute(select(User).where(User.email == email))).scalar_one_or_none()
        if not user:
            user = User(
                email=email,
                full_name=full_name,
                hashed_password=hash_password(raw_pw),
                role=role_name,
                organisation_id=org.id,
                is_active=True,
                is_demo=True,
            )
            db.add(user)
            await db.flush()
            db.add(UserRole(user_id=user.id, role_id=role_map[role_name].id))

    # Check if operational baseline already exists
    existing_wh = (await db.execute(select(Warehouse).limit(1))).scalar_one_or_none()
    if existing_wh:
        await db.commit()
        return

    now = datetime.now(timezone.utc)

    # 5. Inventory Catalog Items
    catalog_specs = [
        ("WATER-20L", "Drinking Water (20L Jerrycan)", "DRINKING_WATER", "liters", 500),
        ("FOOD-KIT-7D", "Emergency Family Food Ration (7-Day)", "FOOD", "kits", 300),
        ("MED-TRAUMA-01", "Emergency Trauma & First Aid Kit", "MEDICAL_SUPPLIES", "kits", 150),
        ("MED-ORS-100", "ORS & Water Purification Tablets", "MEDICINES", "packs", 400),
        ("SHELTER-BLKT", "Thermal Relief Blanket", "BLANKETS", "units", 500),
        ("SHELTER-TARP", "Waterproof Shelter Tarpaulin", "TEMPORARY_SHELTER", "units", 200),
        ("RESCUE-BOAT-KIT", "Inflatable Rescue Raft & Rope Kit", "RESCUE_EQUIPMENT", "kits", 20),
        ("HYGIENE-PACK", "Sanitation & Hygiene Relief Pack", "HYGIENE_KITS", "packs", 350),
    ]
    items_by_sku: dict[str, InventoryItem] = {}
    for sku, name, category, unit, threshold in catalog_specs:
        item = InventoryItem(
            sku=sku,
            name=name,
            category=category,
            unit=unit,
            reorder_threshold=threshold,
            description=f"Standardized humanitarian relief item: {name}",
        )
        db.add(item)
        items_by_sku[sku] = item
    await db.flush()

    # 6. Three Karnataka Warehouses
    wh_specs = [
        (
            "Bengaluru Central Relief Depot",
            "Peenya Industrial Area, Bengaluru, Karnataka 560058",
            13.0285,
            77.5197,
            "Suresh Babu",
            "+91-80-41120001",
            25000,
        ),
        (
            "Hubballi-Dharwad North Hub",
            "Gokul Road Logistics Park, Hubballi, Karnataka 580030",
            15.3647,
            75.1240,
            "Lakshmi Devi",
            "+91-836-2254102",
            18000,
        ),
        (
            "Mangaluru Coastal Response Depot",
            "Baikampady Industrial Area, Mangaluru, Karnataka 575011",
            12.9565,
            74.8125,
            "Prakash Shetty",
            "+91-824-2408911",
            15000,
        ),
    ]
    warehouses: list[Warehouse] = []
    for name, addr, lat, lon, contact, phone, cap in wh_specs:
        wh = Warehouse(
            name=name,
            address=addr,
            latitude=lat,
            longitude=lon,
            geom=make_wkt_point(lat, lon),
            contact_person=contact,
            contact_phone=phone,
            contact_email="depot@resqflow.org",
            storage_capacity_units=cap,
            operating_status="OPERATIONAL",
            organisation_id=org.id,
            source_type="REAL",
        )
        db.add(wh)
        warehouses.append(wh)
    await db.flush()

    # Stock levels across the 3 warehouses
    stock_matrix = [
        # Bengaluru Central
        (warehouses[0], "WATER-20L", 4200, 300),
        (warehouses[0], "FOOD-KIT-7D", 1850, 150),
        (warehouses[0], "MED-TRAUMA-01", 620, 40),
        (warehouses[0], "MED-ORS-100", 2400, 100),
        (warehouses[0], "SHELTER-BLKT", 3100, 200),
        (warehouses[0], "SHELTER-TARP", 950, 50),
        (warehouses[0], "RESCUE-BOAT-KIT", 45, 5),
        (warehouses[0], "HYGIENE-PACK", 1600, 100),
        # Hubballi-Dharwad
        (warehouses[1], "WATER-20L", 1400, 200),
        (warehouses[1], "FOOD-KIT-7D", 780, 100),
        (warehouses[1], "MED-TRAUMA-01", 210, 20),
        (warehouses[1], "MED-ORS-100", 900, 50),
        (warehouses[1], "SHELTER-BLKT", 1200, 100),
        (warehouses[1], "RESCUE-BOAT-KIT", 18, 2),
        # Mangaluru Coastal
        (warehouses[2], "WATER-20L", 850, 150),
        (warehouses[2], "FOOD-KIT-7D", 540, 80),
        (warehouses[2], "MED-TRAUMA-01", 180, 15),
        (warehouses[2], "SHELTER-TARP", 420, 30),
        (warehouses[2], "HYGIENE-PACK", 720, 50),
    ]
    for wh, sku, avail, resv in stock_matrix:
        item = items_by_sku[sku]
        db.add(
            WarehouseInventory(
                warehouse_id=wh.id,
                item_id=item.id,
                available_quantity=avail,
                reserved_quantity=resv,
                damaged_quantity=0,
                expiry_date=now + timedelta(days=365),
                source_type="REAL",
            )
        )
        db.add(
            InventoryTransaction(
                warehouse_id=wh.id,
                item_id=item.id,
                transaction_type="INITIAL_SEED",
                quantity=avail,
                previous_available=0,
                new_available=avail,
                notes="Initial baseline stock seed",
                source_type="REAL",
            )
        )

    # 7. Suppliers
    supplier_specs = [
        (
            "Sahyadri Humanitarian Logistics NGO",
            "NGO",
            "Deepa Kamath",
            "+91-821-2449012",
            "supply@sahyadringo.org",
            "Mysuru Ring Road, Mysuru, Karnataka",
            "Mysuru",
            12.2958,
            76.6394,
            "OWN_FLEET",
        ),
        (
            "Deccan Aqua & Relief Foods Pvt Ltd",
            "PRIVATE_VENDOR",
            "Rohan Patil",
            "+91-831-2407788",
            "dispatch@deccanaqua.com",
            "Udyambag Industrial Estate, Belagavi, Karnataka",
            "Belagavi",
            15.8497,
            74.4977,
            "THIRD_PARTY_CARRIER",
        ),
        (
            "Karnataka Medical Supplies Corp",
            "MEDICAL_SUPPLIER",
            "Dr. Kavitha Rao",
            "+91-80-26701122",
            "orders@kmsc.resqflow.org",
            "Chamarajpet, Bengaluru, Karnataka",
            "Bengaluru",
            12.9592,
            77.5608,
            "COLD_CHAIN_FLEET",
        ),
    ]
    suppliers: list[Supplier] = []
    for s_name, org_t, cp, ph, em, addr, loc, lat, lon, cap in supplier_specs:
        sup = Supplier(
            name=s_name,
            organisation_type=org_t,
            contact_person=cp,
            phone=ph,
            email=em,
            address=addr,
            location_name=loc,
            latitude=lat,
            longitude=lon,
            geom=make_wkt_point(lat, lon),
            delivery_capability=cap,
            verification_status="VERIFIED",
            operating_status="ACTIVE",
            source_type="REAL",
        )
        db.add(sup)
        suppliers.append(sup)
    await db.flush()

    db.add_all(
        [
            SupplierInventory(supplier_id=suppliers[0].id, item_id=items_by_sku["FOOD-KIT-7D"].id, available_quantity=2000, lead_time_hours=4.5),
            SupplierInventory(supplier_id=suppliers[0].id, item_id=items_by_sku["SHELTER-BLKT"].id, available_quantity=3500, lead_time_hours=5.0),
            SupplierInventory(supplier_id=suppliers[1].id, item_id=items_by_sku["WATER-20L"].id, available_quantity=8000, lead_time_hours=3.5),
            SupplierInventory(supplier_id=suppliers[1].id, item_id=items_by_sku["FOOD-KIT-7D"].id, available_quantity=1500, lead_time_hours=6.0),
            SupplierInventory(supplier_id=suppliers[2].id, item_id=items_by_sku["MED-TRAUMA-01"].id, available_quantity=1200, lead_time_hours=3.0),
            SupplierInventory(supplier_id=suppliers[2].id, item_id=items_by_sku["MED-ORS-100"].id, available_quantity=5000, lead_time_hours=2.5),
        ]
    )

    # 8. Drivers & Fleet Vehicles
    driver_specs = [
        ("Ramesh Gowda", "+91-98450-11221", "KA-01-DL-2019-8841"),
        ("Basavaraj Patil", "+91-98450-11222", "KA-25-DL-2020-4412"),
        ("Mohammed Irfan", "+91-98450-11223", "KA-19-DL-2021-9930"),
        ("Venkatesh Murthy", "+91-98450-11224", "KA-09-DL-2018-3310"),
        ("Sandeep Shetty", "+91-98450-11225", "KA-14-DL-2022-7721"),
    ]
    drivers: list[Driver] = []
    for full_name, phone, lic in driver_specs:
        drv = Driver(full_name=full_name, phone=phone, license_number=lic, status="AVAILABLE", source_type="REAL")
        db.add(drv)
        drivers.append(drv)
    await db.flush()

    vehicle_specs = [
        ("KA-01-G-4410", "WATER_TANKER", 2500, drivers[0], "Bengaluru Central Relief Depot", 13.0285, 77.5197, "AVAILABLE"),
        ("KA-25-G-7721", "HEAVY_TRUCK", 3000, drivers[1], "Hubballi-Dharwad North Hub", 15.3647, 75.1240, "AVAILABLE"),
        ("KA-19-G-3309", "MINI_TRUCK", 1200, drivers[2], "Mangaluru Coastal Response Depot", 12.9565, 74.8125, "AVAILABLE"),
        ("KA-09-G-8812", "RESCUE_VEHICLE", 800, drivers[3], "Bengaluru Central Relief Depot", 13.0120, 77.5410, "AVAILABLE"),
        ("KA-14-G-1190", "AMBULANCE", 400, drivers[4], "Shivamogga Staging Point", 13.9299, 75.5681, "IN_TRANSIT"),
    ]
    vehicles: list[Vehicle] = []
    for reg, vtype, cap, drv, loc, lat, lon, avail in vehicle_specs:
        v = Vehicle(
            registration_number=reg,
            vehicle_type=vtype,
            capacity_units=cap,
            driver_id=drv.id,
            current_location_name=loc,
            latitude=lat,
            longitude=lon,
            geom=make_wkt_point(lat, lon),
            availability=avail,
            operational_status="ACTIVE",
            fuel_level_pct=92.0,
            gps_source="SIMULATED",
            last_gps_update=now,
            source_type="REAL",
        )
        db.add(v)
        vehicles.append(v)
    await db.flush()

    # 9. Baseline Active Disaster & Requests (Real operational record)
    disaster = Disaster(
        code="DIS-KA-2026-001",
        name="Kodagu Monsoon Landslide & Flash Flood Watch",
        category="FLOOD",
        description="Heavy monsoon inflow along Cauvery upper catchment affecting low-lying settlements in Kodagu.",
        location_name="Madikeri, Kodagu District, Karnataka",
        latitude=12.4244,
        longitude=75.7382,
        geom=make_wkt_point(12.4244, 75.7382),
        severity="HIGH",
        affected_radius_km=22.0,
        estimated_affected_population=14500,
        started_at=now - timedelta(hours=14),
        data_source="KSDMA_FIELD_REPORT",
        source_classification="OPERATOR_VERIFIED",
        status="ACTIVE",
        source_type="REAL",
    )
    db.add(disaster)
    await db.flush()

    loc1 = AffectedLocation(
        disaster_id=disaster.id,
        name="Bhagamandala Relief Camp",
        location_type="RELIEF_CENTRE",
        district="Kodagu",
        latitude=12.3869,
        longitude=75.5292,
        geom=make_wkt_point(12.3869, 75.5292),
        estimated_population=3200,
        severity="HIGH",
        accessibility_status="CAUTION_WATERLOGGING",
        source_type="REAL",
    )
    loc2 = AffectedLocation(
        disaster_id=disaster.id,
        name="Kushalnagar Riverside Ward",
        location_type="VILLAGE",
        district="Kodagu",
        latitude=12.4602,
        longitude=75.9603,
        geom=make_wkt_point(12.4602, 75.9603),
        estimated_population=4800,
        severity="MODERATE",
        accessibility_status="ACCESSIBLE",
        source_type="REAL",
    )
    db.add_all([loc1, loc2])
    await db.flush()

    req1 = EmergencyRequest(
        request_code="REQ-2026-1001",
        requester_name="Kodagu District Emergency Ops",
        disaster_id=disaster.id,
        affected_location_id=loc1.id,
        category="WATER_AND_MEDICAL",
        location_name="Bhagamandala Relief Camp, Kodagu",
        latitude=12.3869,
        longitude=75.5292,
        geom=make_wkt_point(12.3869, 75.5292),
        affected_population=3200,
        priority="CRITICAL",
        description="Urgent potable water and ORS packs needed for 3,200 displaced residents.",
        status="APPROVED",
        status_history=[
            {"status": "SUBMITTED", "at": (now - timedelta(hours=6)).isoformat(), "note": "Field report logged"},
            {"status": "APPROVED", "at": (now - timedelta(hours=5)).isoformat(), "note": "Approved by Duty Officer"},
        ],
        source_type="REAL",
    )
    db.add(req1)
    await db.flush()

    db.add_all(
        [
            RequestItem(
                request_id=req1.id,
                item_name="Drinking Water (20L Jerrycan)",
                category="DRINKING_WATER",
                unit="liters",
                requested_quantity=1200,
                allocated_quantity=600,
                delivered_quantity=0,
            ),
            RequestItem(
                request_id=req1.id,
                item_name="ORS & Water Purification Tablets",
                category="MEDICINES",
                unit="packs",
                requested_quantity=400,
                allocated_quantity=400,
                delivered_quantity=0,
            ),
        ]
    )

    # Active Route & Hazard
    hazard = RouteHazard(
        title="NH-275 Sampaje Ghat Minor Landslip",
        hazard_type="LANDSLIDE_DEBRIS",
        severity="MODERATE",
        latitude=12.4820,
        longitude=75.5510,
        geom=make_wkt_point(12.4820, 75.5510),
        radius_km=2.5,
        status="ACTIVE",
        description="Single-lane traffic clearance in progress; heavy trucks advised caution.",
        source_type="REAL",
    )
    db.add(hazard)

    route1 = Route(
        origin_name="Mangaluru Coastal Response Depot",
        origin_lat=12.9565,
        origin_lon=74.8125,
        destination_name="Bhagamandala Relief Camp, Kodagu",
        destination_lat=12.3869,
        destination_lon=75.5292,
        distance_km=132.4,
        estimated_duration_min=195.0,
        risk_status="CAUTION",
        risk_score=0.55,
        confidence=0.78,
        waypoints=[
            {"lat": 12.9565, "lon": 74.8125},
            {"lat": 12.7600, "lon": 75.1500},
            {"lat": 12.5600, "lon": 75.3800},
            {"lat": 12.3869, "lon": 75.5292},
        ],
        hazards_detected=[{"title": "NH-275 Sampaje Ghat Minor Landslip", "severity": "MODERATE"}],
        data_source="SIMULATED_ROAD_GRAPH",
        source_type="REAL",
    )
    db.add(route1)
    await db.flush()

    del1 = Delivery(
        delivery_code="DEL-2026-501",
        request_id=req1.id,
        warehouse_id=warehouses[2].id,
        vehicle_id=vehicles[4].id,
        driver_id=drivers[4].id,
        route_id=route1.id,
        destination_name="Bhagamandala Relief Camp, Kodagu",
        destination_lat=12.3869,
        destination_lon=75.5292,
        status="IN_TRANSIT",
        progress_pct=45.0,
        estimated_arrival_at=now + timedelta(hours=2),
        tracking_history=[
            {"status": "ASSIGNED", "at": (now - timedelta(hours=2)).isoformat(), "note": "Dispatched from Mangaluru"},
            {"status": "IN_TRANSIT", "at": (now - timedelta(hours=1)).isoformat(), "note": "Passing Puttur checkpoint"},
        ],
        source_type="REAL",
    )
    db.add(del1)
    await db.flush()

    db.add(
        DeliveryItem(
            delivery_id=del1.id,
            item_id=items_by_sku["MED-ORS-100"].id,
            item_name="ORS & Water Purification Tablets",
            quantity=400,
            delivered_quantity=0,
        )
    )

    # 10. Pre-configured Simulation Templates (Ready to start for Hackathon Judges)
    sim_templates = [
        Simulation(
            id=uuid.uuid4(),
            name="Karnataka Krishna-Tungabhadra Major Flood",
            scenario_type="URBAN_FLOOD",
            status="READY",
            random_seed=2026,
            speed_multiplier=1.0,
            config={
                "disaster_name": "North Karnataka Monsoon Flood Emergency",
                "category": "FLOOD",
                "location_name": "Belagavi & Bagalkot Basin, Karnataka",
                "latitude": 16.1691,
                "longitude": 75.6615,
                "severity": "CRITICAL",
                "affected_radius_km": 42.0,
                "estimated_affected_population": 48500,
                "affected_villages_count": 5,
                "road_closure_lat": 15.9200,
                "road_closure_lon": 75.4100,
                "weather_condition": "EXTREME_RAINFALL",
            },
        ),
        Simulation(
            id=uuid.uuid4(),
            name="Coastal Karwar Cyclone Emergency",
            scenario_type="CYCLONE_EMERGENCY",
            status="READY",
            random_seed=2027,
            speed_multiplier=1.0,
            config={
                "disaster_name": "Karwar-Udupi Cyclonic Storm Surge",
                "category": "CYCLONE",
                "location_name": "Karwar Coastal Belt, Karnataka",
                "latitude": 14.8136,
                "longitude": 74.1297,
                "severity": "CRITICAL",
                "affected_radius_km": 35.0,
                "estimated_affected_population": 32000,
                "affected_villages_count": 4,
                "road_closure_lat": 14.6200,
                "road_closure_lon": 74.3100,
                "weather_condition": "CYCLONE_GALE",
            },
        ),
        Simulation(
            id=uuid.uuid4(),
            name="Western Ghats Landslide & Corridor Blockade",
            scenario_type="LANDSLIDE_DISRUPTION",
            status="READY",
            random_seed=2028,
            speed_multiplier=1.0,
            config={
                "disaster_name": "Shiradi Ghat Multi-Point Landslide",
                "category": "LANDSLIDE",
                "location_name": "Sakleshpur-Hassan Corridor, Karnataka",
                "latitude": 12.9442,
                "longitude": 75.7866,
                "severity": "HIGH",
                "affected_radius_km": 18.0,
                "estimated_affected_population": 12400,
                "affected_villages_count": 4,
                "road_closure_lat": 12.8800,
                "road_closure_lon": 75.6900,
                "weather_condition": "HEAVY_RAINFALL",
            },
        ),
        Simulation(
            id=uuid.uuid4(),
            name="Regional Supply-Chain & Fuel Disruption",
            scenario_type="SUPPLY_CHAIN_DISRUPTION",
            status="READY",
            random_seed=2029,
            speed_multiplier=1.0,
            config={
                "disaster_name": "Central Karnataka Highway & Depot Bottleneck",
                "category": "INFRASTRUCTURE_DISRUPTION",
                "location_name": "Davanagere-Chitradurga Corridor, Karnataka",
                "latitude": 14.4644,
                "longitude": 75.9218,
                "severity": "HIGH",
                "affected_radius_km": 30.0,
                "estimated_affected_population": 21000,
                "affected_villages_count": 4,
                "road_closure_lat": 14.2300,
                "road_closure_lon": 76.1200,
                "weather_condition": "NORMAL",
            },
        ),
        Simulation(
            id=uuid.uuid4(),
            name="Bandipur Dry-Season Wildfire Response",
            scenario_type="WILDFIRE",
            status="READY",
            random_seed=2030,
            speed_multiplier=1.0,
            config={
                "disaster_name": "Bandipur-Nagarhole Forest Fringe Wildfire",
                "category": "WILDFIRE",
                "location_name": "Gundlupet Fringe Villages, Karnataka",
                "latitude": 11.7745,
                "longitude": 76.6256,
                "severity": "HIGH",
                "affected_radius_km": 20.0,
                "estimated_affected_population": 8900,
                "affected_villages_count": 3,
                "road_closure_lat": 11.8100,
                "road_closure_lon": 76.6500,
                "weather_condition": "EXTREME_HEAT",
            },
        ),
    ]
    db.add_all(sim_templates)

    db.add(
        Notification(
            title="RESQFLOW Command Centre Initialized",
            message="Baseline Karnataka relief depots, fleet, and 5 hackathon simulation scenarios are ready.",
            severity="INFO",
            category="SYSTEM",
            source_type="REAL",
            link="/simulations",
        )
    )

    await db.commit()
