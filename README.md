# RESQFLOW — Autonomous Emergency Response & Intelligent Supply Chain Logistics Platform

RESQFLOW is a full-stack, cloud-deployable emergency operations command platform built for the **Hack2Skill PromptWars Hackathon**. It connects disaster intelligence, warehouse inventory, supplier coordination, fleet dispatch, geospatial route risk analysis, and a 9-agent LangGraph AI network with human-in-the-loop approval.

## Core Capabilities

- **Command Centre Dashboard**: Live database-backed KPIs, resource availability charts, recent requests, fleet readiness, AI agent activity, and operational alerts.
- **Disaster Monitoring & Open-Meteo Integration**: Track active disasters, affected locations, and live/cached/fallback meteorological observations (never mislabeled as official warnings).
- **Emergency Request Management**: Priority triage, item-level tracking, status history, and RBAC-protected approvals.
- **Inventory & Warehouse Management**: Auditable stock transactions (`ADD`, `REMOVE`, `RESERVE`, `RELEASE`, `TRANSFER`, `ADJUST`) with database-enforced non-negative stock invariants.
- **Supplier & Fleet Management**: Verified NGO/government/private suppliers, proposed supplier orders requiring confirmation, and fleet GPS tracking (`REAL` vs `SIMULATED` clearly labeled).
- **Live Geospatial Operations Map & Route Risk Engine**: MapLibre GL + OpenStreetMap (with optional Google Maps configuration), hazard intersection detection (`SAFE_AS_REPORTED`, `CAUTION`, `BLOCKED`, `UNKNOWN`), and automatic detour calculation.
- **9-Agent LangGraph Multi-Agent Network**: Collaborative `StateGraph` orchestration across Disaster Intelligence, Situation Assessment, Inventory Intelligence, Relief Allocation, Supplier Coordination, Fleet Management, Route Intelligence, Delivery Monitoring, and Supervisor Orchestrator — with optional Google Gemini integration and deterministic `RULE_BASED` fallback.
- **Reproducible Disaster Simulation Engine**: 5 seeded scenarios (Urban Flood, Cyclone, Landslide, Supply-Chain Disruption, Wildfire) with dynamic road-closure injection, vehicle movement ticks, and isolated reset.

## Technology Stack

- **Frontend**: Next.js (App Router), React, TypeScript, Tailwind CSS, TanStack Query, Recharts, MapLibre GL JS, Lucide React, Vitest.
- **Backend**: Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2.x (async), Alembic, PostgreSQL + PostGIS (with SQLite async fallback for local dev/testing), LangGraph, Google GenAI SDK (`google-genai`), Pytest, Ruff.
- **Cloud Free-Tier Targets**: Vercel (Frontend), Render (Backend Docker), Supabase (PostgreSQL + PostGIS).

## Quick Local Setup

### 1. Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate | Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env
alembic upgrade head
python -m scripts.seed
uvicorn app.main:app --reload --port 8000
```
API docs: `http://localhost:8000/docs` | Health: `http://localhost:8000/health`

### 2. Frontend
```bash
cd frontend
npm install
copy .env.example .env.local
npm run dev
```
Open `http://localhost:3000`. Use the **Hackathon Judge Demo Access** panel on `/login` to sign in as `Operations Manager`, `Logistics Manager`, `Inventory Manager`, `Relief Coordinator`, `Supplier`, `Driver`, or `Viewer`.

## Testing

```bash
# Backend
cd backend && pytest -v && ruff check app tests

# Frontend
cd frontend && npm test && npm run typecheck && npm run build
```

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Database Schema](docs/DATABASE_SCHEMA.md)
- [AI Agent Architecture](docs/AI_AGENT_ARCHITECTURE.md)
- [API Documentation](docs/API_DOCUMENTATION.md)
- [Deployment Guide](docs/DEPLOYMENT.md)
- [Security](docs/SECURITY.md)
- [Hackathon Demo Guide](docs/DEMO_GUIDE.md)

## Data-Source Attribution & Safety Notice

- Weather observations and forecasts are fetched from [Open-Meteo](https://open-meteo.com/) (CC BY 4.0) and labeled `EXTERNAL_LIVE`, `EXTERNAL_CACHED`, or `SIMULATED_FALLBACK`.
- Map tiles use OpenStreetMap (`© OpenStreetMap contributors`) via MapLibre GL JS when Google Maps browser credentials are not configured.
- Simulated disasters, GPS positions, and deterministic route graphs are explicitly tagged `SIMULATED` and never represented as verified real-world data.
