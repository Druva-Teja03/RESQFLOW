import uuid
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ReliefWorkflowRequest(BaseModel):
    disaster_id: Optional[uuid.UUID] = None
    simulation_id: Optional[uuid.UUID] = None
    notes: Optional[str] = None


class ApprovalDecisionRequest(BaseModel):
    decision_notes: Optional[str] = None
    modified_allocations: Optional[List[Dict[str, Any]]] = None


class SimulationCreateRequest(BaseModel):
    name: str
    scenario_type: str = "URBAN_FLOOD"
    random_seed: int = 2026
    speed_multiplier: float = Field(default=1.0, ge=0.25, le=10.0)
    config: Dict[str, Any] = {}


class SimulationControlRequest(BaseModel):
    speed_multiplier: Optional[float] = Field(default=None, ge=0.25, le=10.0)
    severity: Optional[str] = None
    road_closure_lat: Optional[float] = None
    road_closure_lon: Optional[float] = None
    road_closure_title: Optional[str] = None
