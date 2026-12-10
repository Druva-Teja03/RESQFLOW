# RESQFLOW Multi-Agent AI Architecture

RESQFLOW uses **LangGraph** (`StateGraph` over `ReliefWorkflowState`) to orchestrate 9 specialised agents that share typed state and persist structured `AgentOutput` records to `ai_agent_events`.

## Agent Pipeline
1. **Disaster Intelligence Agent**: Evaluates active disasters and fetches Open-Meteo meteorological data.
2. **Situation Assessment Agent**: Computes urgency scores from request priority and estimated affected population.
3. **Inventory Intelligence Agent**: Audits warehouse stock levels, reservations, and reorder-threshold alerts.
4. **Relief Allocation Agent**: Deterministic, explainable proximity-and-urgency scoring model matching requests to nearest available depot stock.
5. **Supplier Coordination Agent**: Identifies fulfillment gaps and prepares `PROPOSED` supplier orders (never auto-purchasing).
6. **Fleet Management Agent**: Matches available vehicles by proximity and capacity.
7. **Route Intelligence Agent**: Evaluates route risk (`SAFE_AS_REPORTED`, `CAUTION`, `BLOCKED`, `UNKNOWN`) against active road hazards and disaster zones, computing detours when needed.
8. **Delivery Monitoring Agent**: Inspects active/delayed deliveries and raises operational alerts.
9. **Supervisor Orchestrator Agent**: Consolidates the operational plan, optionally invokes Google Gemini (`GEMINI_API_KEY`, `GEMINI_MODEL`) for an executive summary (falling back to `RULE_BASED` when unconfigured), and creates a `PENDING` `ApprovalRequest` for human-in-the-loop sign-off.
