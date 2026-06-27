from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.services.jira_service import (
    get_cloud_id,
    get_projects,
    create_ticket,
    get_valid_token_direct,  # Nouvelle fonction
)

router = APIRouter(prefix="/mcp/jira", tags=["mcp-jira"])


@router.get("/get_board")
async def mcp_get_board(db: AsyncSession = Depends(get_db)):
    try:
        access_token = await get_valid_token_direct(db)
        cloud_id = await get_cloud_id(access_token)
        projects = await get_projects(access_token, cloud_id)
        return {"projects": projects}
    except Exception as e:
        raise HTTPException(500, detail=str(e))


class CreateTicketInput(BaseModel):
    project_key: str
    title: str
    description: str = ""
    ticket_type: str = "Task"
    story_points: int | None = None


@router.post("/create_ticket")
async def mcp_create_ticket(
    body: CreateTicketInput,
    db: AsyncSession = Depends(get_db),
):
    try:
        access_token = await get_valid_token_direct(db)
        cloud_id = await get_cloud_id(access_token)
        result = await create_ticket(
            access_token=access_token,
            cloud_id=cloud_id,
            project_key=body.project_key,
            title=body.title,
            description=body.description,
            ticket_type=body.ticket_type,
            story_points=body.story_points,
        )
        return result
    except Exception as e:
        raise HTTPException(500, detail=str(e))


@router.get("/get_projects")
async def mcp_get_projects(db: AsyncSession = Depends(get_db)):
    try:
        access_token = await get_valid_token_direct(db)
        cloud_id = await get_cloud_id(access_token)
        projects = await get_projects(access_token, cloud_id)
        return projects
    except Exception as e:
        raise HTTPException(500, detail=str(e))