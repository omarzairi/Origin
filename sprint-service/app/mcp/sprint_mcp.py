from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import String, cast, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Sprint

router = APIRouter(prefix="/mcp/sprints", tags=["mcp-sprints"])


@router.get("/get_sprint_metrics")
async def mcp_get_sprint_metrics(
    org_id: str,
    db: AsyncSession = Depends(get_db),  # noqa: B008
):
    result = await db.execute(
        select(Sprint).where(Sprint.org_id == org_id)
    )
    sprints = result.scalars().all()
    return {
        "total_sprints": len(sprints),
        "active_sprints":    len([s for s in sprints if str(s.status) == "active"]),
        "completed_sprints": len([s for s in sprints if str(s.status) == "completed"]),
        "sprints": [
            {
                "id":               str(s.id),
                "name":             s.name,
                "status":           str(s.status),
                "planned_points":   s.planned_points,
                "completed_points": s.completed_points,
            }
            for s in sprints
        ],
    }


@router.get("/get_active_sprint")
async def mcp_get_active_sprint(
    org_id: str,
    db: AsyncSession = Depends(get_db),  # noqa: B008
):
    result = await db.execute(
        select(Sprint).where(
            Sprint.org_id == org_id,
            cast(Sprint.status, String) == "active",
        )
    )
    sprint = result.scalar_one_or_none()
    if not sprint:
        raise HTTPException(404, "Aucun sprint actif")
    return {
        "id":               str(sprint.id),
        "name":             sprint.name,
        "goal":             sprint.goal,
        "planned_points":   sprint.planned_points,
        "completed_points": sprint.completed_points,
        "start_date":       str(sprint.start_date),
        "end_date":         str(sprint.end_date),
    }


class UpdateSprintInput(BaseModel):
    sprint_id: UUID
    status: str | None = None
    completed_points: int | None = None
    goal: str | None = None


@router.post("/update_sprint")
async def mcp_update_sprint(
    body: UpdateSprintInput,
    db: AsyncSession = Depends(get_db),  # noqa: B008
):
    result = await db.execute(
        select(Sprint).where(Sprint.id == body.sprint_id)
    )
    sprint = result.scalar_one_or_none()
    if not sprint:
        raise HTTPException(404, "Sprint non trouvé")

    if body.status:
        sprint.status = body.status
    if body.completed_points is not None:
        sprint.completed_points = body.completed_points
    if body.goal:
        sprint.goal = body.goal

    await db.commit()
    await db.refresh(sprint)
    return {"message": "Sprint mis à jour", "sprint_id": str(sprint.id)}