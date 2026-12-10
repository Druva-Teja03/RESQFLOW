# RESQFLOW Hackathon Demo Guide

Follow this repeatable 5-minute sequence to demonstrate RESQFLOW end-to-end.

## 1. Sign In as Operations Manager
1. Open `http://localhost:3000/login` (or your Vercel URL).
2. Under **Hackathon Judge Demo Access**, click **Aarav Sharma (`OPERATIONS_MANAGER`)**.

## 2. Inspect Command Centre & Live Data
1. Observe the 8 database-backed KPI cards, Live Operations Map (Karnataka depots, active Kodagu watch, fleet), and Open-Meteo weather feed on **Disaster Monitoring**.

## 3. Launch the Karnataka Flood Simulation
1. Navigate to **Simulations** (`/simulations`).
2. Locate **Karnataka Krishna-Tungabhadra Major Flood** (`Seed: 2026`).
3. Click **Start Scenario**.
4. The simulation engine deterministically:
   - Creates a `SIMULATED` critical flood disaster.
   - Generates 5 affected relief sectors and emergency water/food requests.
   - Injects a flooded highway bridge road closure.
   - Triggers the **9-agent LangGraph relief workflow** and creates a `PENDING` human approval request.

## 4. Inspect Multi-Agent Collaboration & Approve Plan
1. Navigate to **AI Agent Centre** (`/ai-agents`).
2. Review the 9 agent execution records (`disaster_intelligence` → `supervisor_orchestrator`), confidence scores, data sources, and explainable resource allocations.
3. Click **Approve & Dispatch** on the pending approval banner.
4. This atomically reserves warehouse inventory, assigns available fleet vehicles, computes risk-aware routes, and dispatches deliveries.

## 5. Simulate Vehicle Movement & Dynamic Road Closure
1. Return to **Simulations** (`/simulations`).
2. Click **Advance Vehicle Tick** to move simulated vehicles along their routes and update delivery progress.
3. Click **Inject Road Closure** to add a dynamic road hazard and trigger automatic route recalculation.
4. Open **Live Operations Map** (`/operations`) and **Logistics & Deliveries** (`/logistics`) to view updated route statuses and progress bars.

## 6. Analytics & Clean Reset
1. Open **Analytics & Reports** (`/analytics`) to view database-derived charts, toggle simulated records, or export CSV.
2. Return to **Simulations** and click **Reset** — all `SIMULATED` records are removed while `REAL` operational records remain intact.
