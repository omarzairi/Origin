from fastapi import APIRouter, HTTPException, status, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID

from app.database import get_db
from app.models import Sprint, SprintStatus
from app.schemas import SprintCreate, SprintUpdate, SprintResponse
from app.kafka_producer import emit_event

router = APIRouter(tags=["sprints"])


@router.post("/sprints", response_model=SprintResponse, status_code=201)
async def create_sprint(body: SprintCreate, db: AsyncSession = Depends(get_db)):
    sprint = Sprint(**body.model_dump())
    db.add(sprint)
    await db.commit()
    await db.refresh(sprint)

    await emit_event("sprint.events", {
        "type": "sprint.created",
        "sprint_id": str(sprint.id),
        "org_id": sprint.org_id,
        "name": sprint.name,
    })

    return sprint


@router.get("/sprints", response_model=list[SprintResponse])
async def list_sprints(org_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Sprint).where(Sprint.org_id == org_id))
    return result.scalars().all()


@router.get("/sprints/active", response_model=SprintResponse)
async def get_active_sprint(org_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Sprint).where(
            Sprint.org_id == org_id,
            Sprint.status == SprintStatus.active,
        )
    )
    sprint = result.scalar_one_or_none()
    if not sprint:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No active sprint found")
    return sprint


@router.patch("/sprints/{sprint_id}", response_model=SprintResponse)
async def update_sprint(
    sprint_id: UUID,
    body: SprintUpdate,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Sprint).where(Sprint.id == sprint_id))
    sprint = result.scalar_one_or_none()
    if not sprint:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Sprint not found")
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(sprint, field, value)
    await db.commit()
    await db.refresh(sprint)
    return sprint