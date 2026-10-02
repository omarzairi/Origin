from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db

router = APIRouter(prefix="/sprint_tickets", tags=["sprint_tickets"])

class SprintTicketCreate(BaseModel):
    sprint_id: str
    ticket_key: str

@router.post("/")
async def create_sprint_ticket(
    data: SprintTicketCreate,
    db: AsyncSession = Depends(get_db),  # noqa: B008
):
    try:
        sprint = await db.execute(
            text("SELECT id FROM sprints WHERE id = :id"), {"id": data.sprint_id}
        )
        if not sprint.scalar_one_or_none():
            raise HTTPException(404, "Sprint not found")
        
        await db.execute(
            text(
                "INSERT INTO sprint_tickets (sprint_id, ticket_key) "
                "VALUES (:sprint_id, :ticket_key)"
            ),
            {"sprint_id": data.sprint_id, "ticket_key": data.ticket_key}
        )
        await db.commit()
        return {"status": "ok"}
    except Exception as e:
        raise HTTPException(500, detail=str(e)) from e
@router.get("/{sprint_id}")
async def get_sprint_tickets(
    sprint_id: str,
    db: AsyncSession = Depends(get_db),  # noqa: B008
):
    """Récupère les clés des tickets liés à un sprint."""
    try:
        # Vérifier que le sprint existe
        sprint = await db.execute(text("SELECT id FROM sprints WHERE id = :id"), {"id": sprint_id})
        if not sprint.scalar_one_or_none():
            raise HTTPException(404, "Sprint not found")
        
        # Récupérer les tickets
        result = await db.execute(
            text("SELECT ticket_key FROM sprint_tickets WHERE sprint_id = :sprint_id"),
            {"sprint_id": sprint_id}
        )
        tickets = [row[0] for row in result.fetchall()]
        return {"sprint_id": sprint_id, "ticket_keys": tickets}
    except Exception as e:
        raise HTTPException(500, detail=str(e)) from e