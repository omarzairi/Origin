from datetime import datetime, timedelta
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models import JiraToken

router = APIRouter(tags=["jira-auth"])


# ============================================================
# ATLASSIAN URLS
# ============================================================

JIRA_AUTH_URL = "https://auth.atlassian.com/authorize"

JIRA_TOKEN_URL = "https://auth.atlassian.com/oauth/token"

JIRA_RESOURCES_URL = (
    "https://api.atlassian.com/oauth/token/accessible-resources"
)

JIRA_API_BASE = "https://api.atlassian.com/ex/jira"


# ============================================================
# OAUTH SCOPES
# ============================================================

JIRA_SCOPES = (
    "read:jira-work "
    "write:jira-work "
    "read:jira-user "
    "offline_access"
)


# ============================================================
# 1. START OAUTH
# ============================================================

@router.get("/jira/auth")
async def jira_auth():
    """
    Redirige l'utilisateur vers Atlassian
    pour autoriser l'application.
    """

    params = {
        "audience": "api.atlassian.com",
        "client_id": settings.jira_client_id,
        "scope": JIRA_SCOPES,
        "redirect_uri": settings.jira_redirect_uri,
        "response_type": "code",
        "prompt": "consent",
        "state": "jirainexus_state",
    }

    authorization_url = (
        f"{JIRA_AUTH_URL}?{urlencode(params)}"
    )

    return RedirectResponse(
        url=authorization_url,
        status_code=302,
    )


# ============================================================
# 2. OAUTH CALLBACK
# ============================================================

@router.get("/jira/callback")
async def jira_callback(
    code: str,
    state: str | None = None,
    db: AsyncSession = Depends(get_db),  # noqa: B008
):
    """
    Atlassian redirige ici après le consentement.

    Exemple :
    /jira/callback?code=XXXXX&state=jirainexus_state
    """

    # --------------------------------------------------------
    # Vérification du state
    # --------------------------------------------------------

    if state != "jirainexus_state":
        raise HTTPException(
            status_code=400,
            detail="State OAuth invalide.",
        )

    # --------------------------------------------------------
    # Échange code -> access token
    # --------------------------------------------------------

    async with httpx.AsyncClient() as client:

        response = await client.post(
            JIRA_TOKEN_URL,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            json={
                "grant_type": "authorization_code",
                "client_id": settings.jira_client_id,
                "client_secret": settings.jira_client_secret,
                "code": code,
                "redirect_uri": settings.jira_redirect_uri,
            },
        )

    # --------------------------------------------------------
    # Vérification réponse Atlassian
    # --------------------------------------------------------

    if response.status_code != 200:

        raise HTTPException(
            status_code=400,
            detail={
                "message": "Erreur OAuth2 Jira",
                "status_code": response.status_code,
                "response": response.text,
            },
        )

    tokens = response.json()

    # --------------------------------------------------------
    # Vérification access token
    # --------------------------------------------------------

    if "access_token" not in tokens:

        raise HTTPException(
            status_code=400,
            detail="Atlassian n'a pas retourné de access_token.",
        )

    access_token = tokens["access_token"]

    refresh_token = tokens.get("refresh_token")

    expires_in = tokens.get(
        "expires_in",
        3600,
    )

    expires_at = (
        datetime.utcnow()
        + timedelta(seconds=expires_in)
    )

    # --------------------------------------------------------
    # Sauvegarde DB
    # --------------------------------------------------------

    jira_token = JiraToken(
        org_id="default",
        access_token=access_token,
        refresh_token=refresh_token,
        expires_at=expires_at,
    )

    db.add(jira_token)

    await db.commit()

    await db.refresh(jira_token)

    # --------------------------------------------------------
    # Réponse
    # --------------------------------------------------------

    return {
        "message": "Token Jira sauvegardé OK",
        "expires_in": expires_in,
        "has_refresh_token": refresh_token is not None,
    }


# ============================================================
# 3. REFRESH ACCESS TOKEN
# ============================================================

async def refresh_access_token(
    refresh_token: str,
) -> dict:
    """
    Obtient un nouveau access_token à partir
    du refresh_token.
    """

    async with httpx.AsyncClient() as client:

        response = await client.post(
            JIRA_TOKEN_URL,
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            json={
                "grant_type": "refresh_token",
                "client_id": settings.jira_client_id,
                "client_secret": settings.jira_client_secret,
                "refresh_token": refresh_token,
            },
        )

    if response.status_code != 200:

        raise HTTPException(
            status_code=400,
            detail={
                "message": "Erreur lors du refresh du token Jira",
                "status_code": response.status_code,
                "response": response.text,
            },
        )

    return response.json()


# ============================================================
# 4. GET VALID ACCESS TOKEN
# ============================================================

async def get_valid_access_token(
    db: AsyncSession,
) -> str:

    # --------------------------------------------------------
    # Dernier token
    # --------------------------------------------------------

    result = await db.execute(
        select(JiraToken)
        .order_by(JiraToken.created_at.desc())
    )

    token_record = result.scalars().first()

    if not token_record:

        raise HTTPException(
            status_code=401,
            detail=(
                "Aucun token Jira trouvé. "
                "Authentifiez-vous via /jira/auth."
            ),
        )

    # --------------------------------------------------------
    # Vérification expiration
    # --------------------------------------------------------

    now = datetime.utcnow()

    if token_record.expires_at <= (
        now + timedelta(minutes=5)
    ):

        if not token_record.refresh_token:

            raise HTTPException(
                status_code=401,
                detail=(
                    "Le token Jira est expiré "
                    "et aucun refresh_token n'est disponible."
                ),
            )

        try:

            new_tokens = await refresh_access_token(
                token_record.refresh_token
            )

            # Nouveau access token
            token_record.access_token = (
                new_tokens["access_token"]
            )

            # Atlassian peut retourner un nouveau
            # refresh token.
            if new_tokens.get("refresh_token"):

                token_record.refresh_token = (
                    new_tokens["refresh_token"]
                )

            # Nouvelle expiration
            token_record.expires_at = (
                datetime.utcnow()
                + timedelta(
                    seconds=new_tokens.get(
                        "expires_in",
                        3600,
                    )
                )
            )

            await db.commit()

            await db.refresh(token_record)

        except Exception as e:

            raise HTTPException(
                status_code=401,
                detail=(
                    f"Impossible de rafraîchir "
                    f"le token Jira: {str(e)}"
                ),
            ) from e

    return token_record.access_token


# ============================================================
# 5. GET CLOUD ID
# ============================================================

async def get_cloud_id(
    access_token: str,
) -> str:
    """
    Récupère le cloudId du site Jira accessible.
    """

    async with httpx.AsyncClient() as client:

        response = await client.get(
            JIRA_RESOURCES_URL,
            headers={
                "Authorization": (
                    f"Bearer {access_token}"
                ),
                "Accept": "application/json",
            },
        )

    if response.status_code != 200:

        raise HTTPException(
            status_code=400,
            detail={
                "message": (
                    "Impossible de récupérer "
                    "les sites Jira accessibles."
                ),
                "status_code": response.status_code,
                "response": response.text,
            },
        )

    sites = response.json()

    if not sites:

        raise HTTPException(
            status_code=404,
            detail=(
                "Aucun site Jira accessible "
                "avec ce token."
            ),
        )

    # Premier site pour le moment
    return sites[0]["id"]


# ============================================================
# 6. GET JIRA PROJECTS
# ============================================================

async def get_projects(
    access_token: str,
    cloud_id: str,
) -> list:

    url = (
        f"{JIRA_API_BASE}/"
        f"{cloud_id}/"
        f"rest/api/3/project"
    )

    async with httpx.AsyncClient() as client:

        response = await client.get(
            url,
            headers={
                "Authorization": (
                    f"Bearer {access_token}"
                ),
                "Accept": "application/json",
            },
        )

    if response.status_code != 200:

        raise HTTPException(
            status_code=400,
            detail={
                "message": (
                    "Impossible de récupérer "
                    "les projets Jira."
                ),
                "status_code": response.status_code,
                "response": response.text,
            },
        )

    return response.json()


# ============================================================
# 7. ENDPOINT GET PROJECTS
# ============================================================

@router.get("/jira/projects")
async def jira_projects(
    db: AsyncSession = Depends(get_db),  # noqa: B008
):
    """
    Retourne les projets Jira accessibles.

    Le backend :
        1. récupère le token
        2. récupère le cloudId
        3. récupère les projets
    """

    access_token = await get_valid_access_token(db)

    cloud_id = await get_cloud_id(
        access_token
    )

    projects = await get_projects(
        access_token,
        cloud_id,
    )

    return {
        "cloud_id": cloud_id,
        "projects": projects,
    }


# ============================================================
# 8. CREATE JIRA ISSUE
# ============================================================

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
            "project": {
                "key": project_key
            },

            "summary": title,

            "description": {
                "type": "doc",
                "version": 1,
                "content": [
                    {
                        "type": "paragraph",
                        "content": [
                            {
                                "type": "text",
                                "text": description,
                            }
                        ],
                    }
                ],
            },

            "issuetype": {
                "name": ticket_type
            },
        }
    }

    # --------------------------------------------------------
    # Story points
    # --------------------------------------------------------

    if story_points is not None:

        payload["fields"]["story_points"] = (
            story_points
        )

    # --------------------------------------------------------
    # URL
    # --------------------------------------------------------

    url = (
        f"{JIRA_API_BASE}/"
        f"{cloud_id}/"
        f"rest/api/3/issue"
    )

    async with httpx.AsyncClient() as client:

        response = await client.post(
            url,
            headers={
                "Authorization": (
                    f"Bearer {access_token}"
                ),
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            json=payload,
        )

    if response.status_code not in (200, 201):

        raise HTTPException(
            status_code=400,
            detail={
                "message": (
                    "Impossible de créer "
                    "le ticket Jira."
                ),
                "status_code": response.status_code,
                "response": response.text,
            },
        )

    return response.json()


# ============================================================
# 9. TEST CREATE TICKET ENDPOINT
# ============================================================

@router.post("/jira/tickets")
async def create_jira_ticket(
    project_key: str,
    title: str,
    description: str = "",
    ticket_type: str = "Task",
    story_points: int | None = None,
    db: AsyncSession = Depends(get_db),  # noqa: B008
):

    access_token = await get_valid_access_token(db)

    cloud_id = await get_cloud_id(
        access_token
    )

    ticket = await create_ticket(
        access_token=access_token,
        cloud_id=cloud_id,
        project_key=project_key,
        title=title,
        description=description,
        ticket_type=ticket_type,
        story_points=story_points,
    )

    return ticket