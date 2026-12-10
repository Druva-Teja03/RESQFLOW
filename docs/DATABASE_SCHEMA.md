# RESQFLOW Database Schema

All 30 core entities are defined in `backend/app/models/` using UUID primary keys, foreign keys, timestamps, and `source_type` / `simulation_id` tracking for simulation isolation.

## Entity Groups
1. **Identity & RBAC (`models/users.py`)**: `users`, `roles`, `permissions`, `user_roles`, `organisations`
2. **Disasters (`models/disasters.py`)**: `disasters`, `affected_locations`
3. **Requests (`models/requests.py`)**: `emergency_requests`, `request_items`
4. **Inventory & Warehouses (`models/inventory.py`)**: `warehouses`, `inventory_items`, `warehouse_inventory` (with `CHECK (available_quantity >= 0)` invariants), `inventory_transactions`
5. **Suppliers (`models/suppliers.py`)**: `suppliers`, `supplier_inventory`, `supplier_orders`
6. **Fleet, Routes & Deliveries (`models/logistics.py`)**: `drivers`, `vehicles`, `routes`, `route_hazards`, `deliveries`, `delivery_items`
7. **AI Agents & Approvals (`models/agents.py`)**: `ai_agent_runs`, `ai_agent_events`, `relief_allocations`, `approval_requests`
8. **System & Simulation (`models/system.py`)**: `audit_logs`, `notifications`, `simulations`, `simulation_events`

## Migrations
Alembic (`backend/migrations/`) manages schema versioning. On PostgreSQL, `001` enables `CREATE EXTENSION IF NOT EXISTS postgis;`.
