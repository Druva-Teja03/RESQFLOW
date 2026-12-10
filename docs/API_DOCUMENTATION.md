# RESQFLOW API Documentation

Interactive OpenAPI/Swagger documentation is served at `/docs` and ReDoc at `/redoc`.

## Base Prefix: `/api/v1`

- **Health**: `GET /health`
- **Auth**: `POST /auth/login`, `POST /auth/register`, `POST /auth/refresh`, `GET /auth/me`, `GET /auth/demo-accounts`, `GET /auth/users`, `PATCH /auth/users/{id}/role`
- **Dashboard**: `GET /dashboard/overview`
- **Disasters**: `GET /disasters`, `POST /disasters`, `GET /disasters/{id}`, `PATCH /disasters/{id}`, `POST /disasters/{id}/locations`, `GET /disasters/weather/live`
- **Emergency Requests**: `GET /emergency-requests`, `POST /emergency-requests`, `PATCH /emergency-requests/{id}/status`
- **Inventory & Warehouses**: `GET /warehouses`, `POST /warehouses`, `PATCH /warehouses/{id}`, `DELETE /warehouses/{id}`, `GET /inventory`, `GET /inventory/catalog`, `POST /inventory/transactions`, `GET /inventory/transactions`
- **Suppliers**: `GET /suppliers`, `POST /suppliers`, `GET /suppliers/orders`, `POST /suppliers/orders`, `POST /suppliers/orders/{id}/confirm`
- **Fleet, Routes & Deliveries**: `GET /vehicles`, `POST /vehicles`, `PATCH /vehicles/{id}/gps`, `GET /drivers`, `GET /route-hazards`, `POST /route-planning/recommend`, `GET /deliveries`, `POST /deliveries`, `PATCH /deliveries/{id}/status`
- **AI & Approvals**: `POST /ai/workflows/relief-response`, `GET /ai/workflows`, `GET /ai/workflows/{run_id}`, `GET /approvals`, `POST /approvals/{id}/approve`, `POST /approvals/{id}/reject`
- **Simulations**: `GET /simulations`, `POST /simulations`, `POST /simulations/{id}/start`, `POST /simulations/{id}/pause`, `POST /simulations/{id}/resume`, `POST /simulations/{id}/tick`, `POST /simulations/{id}/inject-road-closure`, `POST /simulations/{id}/reset`
- **Analytics, Notifications & Events**: `GET /analytics/overview`, `GET /analytics/export/csv`, `GET /notifications`, `POST /notifications/{id}/read`, `GET /audit-logs`, `GET /events` (SSE)
