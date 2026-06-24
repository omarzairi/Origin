from pydantic import BaseModel
from uuid import UUID
from datetime import date
from typing import Optional
from app.models import SprintStatus

class SprintCreate(BaseModel):
    org_id: str
    name: str
    goal: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    planned_points: int = 0

class SprintUpdate(BaseModel):
    name: Optional[str] = None
    goal: Optional[str] = None
    status: Optional[SprintStatus] = None
    completed_points: Optional[int] = None

class SprintResponse(BaseModel):
    id: UUID
    org_id: str
    name: str
    goal: Optional[str]
    status: SprintStatus
    start_date: Optional[date]
    end_date: Optional[date]
    planned_points: int
    completed_points: int
    velocity_avg: Optional[float]

    model_config = {"from_attributes": True}