"""Sprint API v1. Contract: shared/api/sprints.openapi.yaml.

Stub — endpoints return 501 until the Sprint CRUD is implemented.
"""
from fastapi import APIRouter, HTTPException, status

router = APIRouter(tags=["sprints"])


@router.get("/sprints")
async def list_sprints(org_id: str, status_filter: str | None = None):
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, "Sprint listing not yet implemented")


@router.get("/sprints/active")
async def get_active_sprint(org_id: str):
    """Consumed by the Meeting agent to attach action items to the active sprint."""
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, "Active-sprint lookup not yet implemented")
