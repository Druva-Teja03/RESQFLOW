from typing import Any, Dict, List, Optional, TypedDict

from pydantic import BaseModel, Field


class AgentOutput(BaseModel):
    agent: str
    status: str = "completed"
    findings: List[Dict[str, Any]] = Field(default_factory=list)
    recommended_actions: List[Dict[str, Any]] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0, default=0.85)
    data_sources: List[str] = Field(default_factory=list)
    requires_human_approval: bool = False
    execution_ms: int = 0


class ReliefWorkflowState(TypedDict, total=False):
    run_id: str
    disaster_id: Optional[str]
    simulation_id: Optional[str]
    source_type: str
    disasters: List[Dict[str, Any]]
    affected_locations: List[Dict[str, Any]]
    weather_reports: List[Dict[str, Any]]
    requests: List[Dict[str, Any]]
    warehouses: List[Dict[str, Any]]
    inventory: List[Dict[str, Any]]
    suppliers: List[Dict[str, Any]]
    vehicles: List[Dict[str, Any]]
    hazards: List[Dict[str, Any]]
    deliveries: List[Dict[str, Any]]

    # Agent outputs
    agent_outputs: List[Dict[str, Any]]
    urgency_rankings: List[Dict[str, Any]]
    proposed_allocations: List[Dict[str, Any]]
    proposed_supplier_orders: List[Dict[str, Any]]
    route_recommendations: List[Dict[str, Any]]
    vehicle_assignments: List[Dict[str, Any]]
    delivery_alerts: List[Dict[str, Any]]
    executive_summary: Dict[str, Any]
    provider_used: str
    model_used: Optional[str]
