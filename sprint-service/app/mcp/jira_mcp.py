from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
import httpx
from app.database import get_db
from app.services.jira_service import (
    get_cloud_id,
    get_projects,
    create_ticket,
    get_valid_token_direct,
)

router = APIRouter(prefix="/mcp/jira", tags=["mcp-jira"])

# ── MODELS ──────────────────────────────────────────────

class CreateTicketInput(BaseModel):
    project_key: str
    title: str
    description: str = ""
    ticket_type: str = "Task"
    story_points: int | None = None


class CreateSprintRequest(BaseModel):
    org_id: str
    name: str
    goal: str
    start_date: str
    end_date: str
    board_id: str


# ── ROUTES ──────────────────────────────────────────────

@router.get("/get_board")
async def mcp_get_board(db: AsyncSession = Depends(get_db)):
    try:
        access_token = await get_valid_token_direct(db)
        cloud_id = await get_cloud_id(access_token)

        projects = await get_projects(access_token, cloud_id)

        async with httpx.AsyncClient() as client:
            for project in projects:
                resp = await client.get(
                    f"https://api.atlassian.com/ex/jira/{cloud_id}/rest/api/3/search/jql",
                    headers={"Authorization": f"Bearer {access_token}"},
                    params={
                        "jql": f"project={project['key']} ORDER BY created DESC",
                        "maxResults": 50,
                        "fields": "summary,status,priority,assignee,customfield_10016,issuetype",
                    },
                )
                data = resp.json()
                project["issues"] = data.get("issues", [])

        return {"projects": projects}
    except Exception as e:
        raise HTTPException(500, detail=str(e))


@router.post("/create_sprint")
async def create_sprint_mcp(request: CreateSprintRequest):
    """
    Crée un sprint dans Jira via l'API Jira.
    """
    try:
        from app.integrations.jira.client import JiraClient
        
        client = JiraClient(request.org_id)
        sprint = await client.create_sprint(
            name=request.name,
            goal=request.goal,
            start_date=request.start_date,
            end_date=request.end_date,
            board_id=request.board_id
        )
        return sprint
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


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