import httpx
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models import JiraToken
from app.config import settings

JIRA_API_BASE = "https://api.atlassian.com/ex/jira"
AUTH_URL = "https://auth.atlassian.com/oauth/token"


# ==================== FONCTIONS EXISTANTES ====================

async def get_cloud_id(access_token: str) -> str:
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            "https://api.atlassian.com/oauth/token/accessible-resources",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        sites = resp.json()
        if not sites:
            raise ValueError("Aucun site Jira accessible. Vérifiez votre token.")
        return sites[0]["id"]


async def get_projects(access_token: str, cloud_id: str) -> list:
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"{JIRA_API_BASE}/{cloud_id}/rest/api/3/project",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        return resp.json()


async def create_ticket(
    access_token: str,
    cloud_id: str,
    project_key: str,
    title: str,
    description: str = "",
    ticket_type: str = "Task",
    story_points: int | None = None,
) -> dict:
    payload = {
        "fields": {
            "project": {"key": project_key},
            "summary": title,
            "description": {
                "type": "doc",
                "version": 1,
                "content": [
                    {
                        "type": "paragraph",
                        "content": [{"type": "text", "text": description}],
                    }
                ],
            },
            "issuetype": {"name": ticket_type},
        }
    }
    if story_points:
        payload["fields"]["story_points"] = story_points

    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{JIRA_API_BASE}/{cloud_id}/rest/api/3/issue",
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json",
            },
            json=payload,
        )
        return resp.json()


# ==================== NOUVELLES FONCTIONS POUR LE REFRESH AUTO ====================

async def refresh_access_token(refresh_token: str) -> dict:
    """Rafraîchit le token Jira en utilisant le refresh_token"""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            AUTH_URL,
            data={
                "grant_type": "refresh_token",
                "client_id": settings.JIRA_CLIENT_ID,
                "client_secret": settings.JIRA_CLIENT_SECRET,
                "refresh_token": refresh_token
            }
        )
        if response.status_code != 200:
            raise Exception(f"Erreur refresh token: {response.status_code} - {response.text}")
        return response.json()


async def get_valid_access_token(db: AsyncSession) -> str:
    """
    Récupère un token Jira valide.
    Si le token expire dans moins de 5 minutes, le rafraîchit automatiquement.
    """
    # Récupérer le dernier token
    result = await db.execute(
        select(JiraToken).order_by(JiraToken.created_at.desc())
    )
    token_record = result.scalar_one_or_none()
    
    if not token_record:
        raise ValueError("Aucun token Jira trouvé. Veuillez vous authentifier.")
    
    # Vérifier si le token expire bientôt (moins de 5 minutes)
    if token_record.expires_at < datetime.utcnow() + timedelta(minutes=5):
        try:
            print("🔄 Rafraîchissement du token Jira...")
            new_tokens = await refresh_access_token(token_record.refresh_token)
            
            # Mettre à jour le token dans la base
            token_record.access_token = new_tokens["access_token"]
            token_record.refresh_token = new_tokens.get("refresh_token", token_record.refresh_token)
            token_record.expires_at = datetime.utcnow() + timedelta(seconds=new_tokens["expires_in"])
            await db.commit()
            await db.refresh(token_record)
            
            print("✅ Token Jira rafraîchi automatiquement !")
            print(f"   Nouvelle expiration : {token_record.expires_at}")
            
        except Exception as e:
            print(f"⚠️ Erreur lors du refresh du token Jira: {e}")
            # Si le refresh échoue, on utilise l'ancien token (peut-être encore valide)
            pass
    
    return token_record.access_token


async def get_valid_token_direct(db: AsyncSession) -> str:
    """Version simplifiée pour les endpoints"""
    try:
        return await get_valid_access_token(db)
    except Exception as e:
        raise ValueError(f"Erreur token Jira: {str(e)}")