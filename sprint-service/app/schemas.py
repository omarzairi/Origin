from datetime import date
from uuid import UUID

from pydantic import BaseModel

from app.models import SprintStatus


class SprintCreate(BaseModel):
    org_id: str
    name: str
    goal: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    planned_points: int = 0


class SprintUpdate(BaseModel):
    name: str | None = None
    goal: str | None = None
    status: SprintStatus | None = None
    completed_points: int | None = None


class SprintResponse(BaseModel):
    id: UUID
    org_id: str
    name: str
    goal: str | None
    status: SprintStatus
    start_date: date | None
    end_date: date | None
    planned_points: int
    completed_points: int
    velocity_avg: float | None

    model_config = {"from_attributes": True}