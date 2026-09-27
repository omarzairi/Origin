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
async def create_sprint_mcp(
    request: CreateSprintRequest,
    db: AsyncSession = Depends(get_db),
):
    try:
        access_token = await get_valid_token_direct(db)
        cloud_id = await get_cloud_id(access_token)

        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"https://api.atlassian.com/ex/jira/{cloud_id}/rest/agile/1.0/sprint",
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json",
                },
                json={
                    "name": request.name,
                    "goal": request.goal,
                    "startDate": request.start_date,
                    "endDate": request.end_date,
                    "originBoardId": int(request.board_id),
                },
            )
            return resp.json()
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
class UpdateTicketInput(BaseModel):
    issue_key: str
    status: str | None = None
    assignee_account_id: str | None = None
    story_points: int | None = None

@router.post("/update_ticket")
async def mcp_update_ticket(
    body: UpdateTicketInput,
    db: AsyncSession = Depends(get_db),
):
    try:
        access_token = await get_valid_token_direct(db)
        cloud_id = await get_cloud_id(access_token)

        async with httpx.AsyncClient() as client:
            # Update fields
            fields = {}
            if body.story_points is not None:
                fields["customfield_10016"] = body.story_points
            if body.assignee_account_id:
                fields["assignee"] = {"accountId": body.assignee_account_id}

            if fields:
                await client.put(
                    f"https://api.atlassian.com/ex/jira/{cloud_id}/rest/api/3/issue/{body.issue_key}",
                    headers={"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"},
                    json={"fields": fields},
                )

            # Transition status
            if body.status:
                transitions_resp = await client.get(
                    f"https://api.atlassian.com/ex/jira/{cloud_id}/rest/api/3/issue/{body.issue_key}/transitions",
                    headers={"Authorization": f"Bearer {access_token}"},
                )
                transitions = transitions_resp.json().get("transitions", [])
                transition_id = next(
                    (t["id"] for t in transitions if t["name"].lower() == body.status.lower()),
                    None,
                )
                if transition_id:
                    await client.post(
                        f"https://api.atlassian.com/ex/jira/{cloud_id}/rest/api/3/issue/{body.issue_key}/transitions",
                        headers={"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"},
                        json={"transition": {"id": transition_id}},
                    )

        return {"message": f"Ticket {body.issue_key} mis à jour"}
    except Exception as e:
        raise HTTPException(500, detail=str(e))
class UpdateTicketInput(BaseModel):
    issue_key: str
    status: str | None = None
    assignee_account_id: str | None = None
    story_points: int | None = None

@router.post("/update_ticket")
async def mcp_update_ticket(
    body: UpdateTicketInput,
    db: AsyncSession = Depends(get_db),
):
    try:
        access_token = await get_valid_token_direct(db)
        cloud_id = await get_cloud_id(access_token)

        async with httpx.AsyncClient() as client:
            # Update fields
            fields = {}
            if body.story_points is not None:
                fields["customfield_10016"] = body.story_points
            if body.assignee_account_id:
                fields["assignee"] = {"accountId": body.assignee_account_id}

            if fields:
                await client.put(
                    f"https://api.atlassian.com/ex/jira/{cloud_id}/rest/api/3/issue/{body.issue_key}",
                    headers={"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"},
                    json={"fields": fields},
                )

            # Transition status
            if body.status:
                transitions_resp = await client.get(
                    f"https://api.atlassian.com/ex/jira/{cloud_id}/rest/api/3/issue/{body.issue_key}/transitions",
                    headers={"Authorization": f"Bearer {access_token}"},
                )
                transitions = transitions_resp.json().get("transitions", [])
                transition_id = next(
                    (t["id"] for t in transitions if t["name"].lower() == body.status.lower()),
                    None,
                )
                if transition_id:
                    await client.post(
                        f"https://api.atlassian.com/ex/jira/{cloud_id}/rest/api/3/issue/{body.issue_key}/transitions",
                        headers={"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"},
                        json={"transition": {"id": transition_id}},
                    )

        return {"message": f"Ticket {body.issue_key} mis à jour"}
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