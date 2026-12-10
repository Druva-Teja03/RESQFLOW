import uuid
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_user, require_permission
from app.core.permissions import Permission
from app.db.session import get_db
from app.models.system import Simulation
from app.models.users import User
from app.schemas.agents import SimulationControlRequest, SimulationCreateRequest
from app.simulation.engine import (
    advance_simulation_tick,
    inject_road_closure_and_recalculate,
    reset_simulation,
    start_simulation,
)

router = APIRouter(prefix="/simulations", tags=["Simulations"])


@router.get("")
async def list_simulations(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    sims = (
        await db.execute(select(Simulation).options(selectinload(Simulation.events)).order_by(Simulation.name))
    ).scalars().all()
    return [
        {
            "id": str(s.id),
            "name": s.name,
            "scenario_type": s.scenario_type,
            "status": s.status,
            "random_seed": s.random_seed,
            "speed_multiplier": s.speed_multiplier,
            "config": s.config,
            "disaster_id": str(s.disaster_id) if s.disaster_id else None,
            "started_at": s.started_at.isoformat() if s.started_at else None,
            "events": [
                {
                    "id": str(e.id),
                    "event_type": e.event_type,
                    "title": e.title,
                    "payload": e.payload,
                    "occurred_at": e.occurred_at.isoformat(),
                }
                for e in sorted(s.events, key=lambda x: x.occurred_at, reverse=True)[:15]
            ],
        }
        for s in sims
    ]


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_simulation(
    payload: SimulationCreateRequest,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission(Permission.SIMULATION_RUN)),
) -> Dict[str, Any]:
    sim = Simulation(
        name=payload.name,
        scenario_type=payload.scenario_type.upper(),
        status="READY",
        random_seed=payload.random_seed,
        speed_multiplier=payload.speed_multiplier,
        config=payload.config,
    )
    db.add(sim)
    await db.commit()
    return {"id": str(sim.id), "name": sim.name, "status": sim.status}


@router.post("/{sim_id}/start")
async def api_start_simulation(
    sim_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission(Permission.SIMULATION_RUN)),
) -> Dict[str, Any]:
    sim = (await db.execute(select(Simulation).where(Simulation.id == sim_id))).scalar_one_or_none()
    if not sim:
        raise HTTPException(status_code=404, detail="Simulation not found.")
    return await start_simulation(db, sim, triggered_by=current_user.id)


@router.post("/{sim_id}/pause")
async def api_pause_simulation(
    sim_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission(Permission.SIMULATION_RUN)),
) -> Dict[str, Any]:
    sim = (await db.execute(select(Simulation).where(Simulation.id == sim_id))).scalar_one_or_none()
    if not sim:
        raise HTTPException(status_code=404, detail="Simulation not found.")
    sim.status = "PAUSED"
    await db.commit()
    return {"simulation_id": str(sim.id), "status": sim.status}


@router.post("/{sim_id}/resume")
async def api_resume_simulation(
    sim_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission(Permission.SIMULATION_RUN)),
) -> Dict[str, Any]:
    sim = (await db.execute(select(Simulation).where(Simulation.id == sim_id))).scalar_one_or_none()
    if not sim:
        raise HTTPException(status_code=404, detail="Simulation not found.")
    sim.status = "RUNNING"
    await db.commit()
    return {"simulation_id": str(sim.id), "status": sim.status}


@router.post("/{sim_id}/tick")
async def api_tick_simulation(
    sim_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission(Permission.SIMULATION_RUN)),
) -> Dict[str, Any]:
    sim = (await db.execute(select(Simulation).where(Simulation.id == sim_id))).scalar_one_or_none()
    if not sim:
        raise HTTPException(status_code=404, detail="Simulation not found.")
    return await advance_simulation_tick(db, sim)


@router.post("/{sim_id}/inject-road-closure")
async def api_inject_road_closure(
    sim_id: uuid.UUID,
    payload: SimulationControlRequest,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission(Permission.SIMULATION_RUN)),
) -> Dict[str, Any]:
    sim = (await db.execute(select(Simulation).where(Simulation.id == sim_id))).scalar_one_or_none()
    if not sim:
        raise HTTPException(status_code=404, detail="Simulation not found.")
    return await inject_road_closure_and_recalculate(
        db,
        sim,
        lat=payload.road_closure_lat,
        lon=payload.road_closure_lon,
        title=payload.road_closure_title,
    )


@router.post("/{sim_id}/speed")
async def api_update_speed(
    sim_id: uuid.UUID,
    payload: SimulationControlRequest,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission(Permission.SIMULATION_RUN)),
) -> Dict[str, Any]:
    sim = (await db.execute(select(Simulation).where(Simulation.id == sim_id))).scalar_one_or_none()
    if not sim:
        raise HTTPException(status_code=404, detail="Simulation not found.")
    if payload.speed_multiplier is not None:
        sim.speed_multiplier = payload.speed_multiplier
    await db.commit()
    return {"simulation_id": str(sim.id), "speed_multiplier": sim.speed_multiplier}


@router.post("/{sim_id}/reset")
async def api_reset_simulation(
    sim_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission(Permission.SIMULATION_RUN)),
) -> Dict[str, Any]:
    sim = (await db.execute(select(Simulation).where(Simulation.id == sim_id))).scalar_one_or_none()
    if not sim:
        raise HTTPException(status_code=404, detail="Simulation not found.")
    await reset_simulation(db, sim)
    return {"simulation_id": str(sim.id), "status": sim.status, "message": "Simulation reset cleanly."}
