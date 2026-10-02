from datetime import datetime, timedelta

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import JiraToken

JIRA_API_BASE = "https://api.atlassian.com/ex/jira"
AUTH_URL = "https://auth.atlassian.com/oauth/token"


# ============================================================
# RÉCUPÉRER LE CLOUD ID DU SITE QUI CONTIENT LE PROJET
# ============================================================

async def get_cloud_id(access_token: str) -> str:
    async with httpx.AsyncClient() as client:

        # Récupérer les sites Jira accessibles
        resp = await client.get(
            "https://api.atlassian.com/oauth/token/accessible-resources",
            headers={
                "Authorization": f"Bearer {access_token}"
            },
        )

        resp.raise_for_status()

        sites = resp.json()

        if not sites:
            raise ValueError(
                "Aucun site Jira accessible avec ce compte OAuth."
            )

        print("🔎 Sites Jira accessibles :")

        for site in sites:
            print(
                f"   - {site.get('name')} | "
                f"{site.get('url')} | "
                f"cloud_id={site.get('id')}"
            )

        # Projet configuré dans .env
        project_key = settings.jira_project_key

        print(
            f"🔎 Recherche du projet Jira : {project_key}"
        )

        # Chercher le projet dans chaque site
        for site in sites:

            cloud_id = site["id"]
            site_name = site.get("name")
            site_url = site.get("url")

            project_resp = await client.get(
                f"{JIRA_API_BASE}/{cloud_id}/rest/api/3/project/{project_key}",
                headers={
                    "Authorization": f"Bearer {access_token}"
                },
            )

            if project_resp.status_code == 200:

                project = project_resp.json()

                print(
                    f"✅ Projet trouvé ! "
                    f"{project.get('key')} - "
                    f"{project.get('name')}"
                )

                print(
                    f"🌐 Site sélectionné : "
                    f"{site_name} ({site_url})"
                )

                print(
                    f"🆔 Cloud ID : {cloud_id}"
                )

                return cloud_id

            print(
                f"❌ Projet {project_key} absent de "
                f"{site_name} "
                f"(HTTP {project_resp.status_code})"
            )

        raise ValueError(
            f"Le projet Jira '{project_key}' n'a été trouvé "
            f"dans aucun site Jira accessible."
        )


# ============================================================
# RÉCUPÉRER LES PROJETS
# ============================================================

async def get_projects(
    access_token: str,
    cloud_id: str
) -> list:

    async with httpx.AsyncClient() as client:

        resp = await client.get(
            f"{JIRA_API_BASE}/{cloud_id}/rest/api/3/project",
            headers={
                "Authorization": f"Bearer {access_token}"
            },
        )

        resp.raise_for_status()

        return resp.json()


# ============================================================
# CRÉER UN TICKET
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
                                "text": description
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

    

    async with httpx.AsyncClient() as client:

        resp = await client.post(
            f"{JIRA_API_BASE}/{cloud_id}/rest/api/3/issue",
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json",
            },
            json=payload,
        )
        print("===== JIRA CREATE ISSUE =====")
        print("STATUS:", resp.status_code)
        print("RESPONSE:", resp.text)
        print("PAYLOAD:", payload)
        print("=============================")
        resp.raise_for_status()

        return resp.json()


# ============================================================
# REFRESH TOKEN
# ============================================================

async def refresh_access_token(
    refresh_token: str
) -> dict:

    async with httpx.AsyncClient() as client:

        response = await client.post(
            AUTH_URL,
            data={
                "grant_type": "refresh_token",

                # IMPORTANT :
                # config.py utilise lowercase
                "client_id": settings.jira_client_id,
                "client_secret": settings.jira_client_secret,

                "refresh_token": refresh_token,
            },
        )

        if response.status_code != 200:

            raise Exception(
                f"Erreur refresh token: "
                f"{response.status_code} - "
                f"{response.text}"
            )

        return response.json()


# ============================================================
# TOKEN VALIDE
# ============================================================

async def get_valid_access_token(
    db: AsyncSession
) -> str:

    result = await db.execute(
        select(JiraToken)
        .order_by(JiraToken.created_at.desc())
    )

    token_record = result.scalar_one_or_none()

    if not token_record:

        raise ValueError(
            "Aucun token Jira trouvé. "
            "Veuillez vous authentifier."
        )

    # Token expire dans moins de 5 minutes
    if token_record.expires_at < (
        datetime.utcnow() + timedelta(minutes=5)
    ):

        try:

            print("🔄 Rafraîchissement du token Jira...")

            new_tokens = await refresh_access_token(
                token_record.refresh_token
            )

            token_record.access_token = (
                new_tokens["access_token"]
            )

            token_record.refresh_token = (
                new_tokens.get(
                    "refresh_token",
                    token_record.refresh_token
                )
            )

            token_record.expires_at = (
                datetime.utcnow()
                + timedelta(
                    seconds=new_tokens["expires_in"]
                )
            )

            await db.commit()
            await db.refresh(token_record)

            print(
                "✅ Token Jira rafraîchi automatiquement !"
            )

            print(
                f"   Nouvelle expiration : "
                f"{token_record.expires_at}"
            )

        except Exception as e:

            print(
                f"⚠️ Erreur lors du refresh "
                f"du token Jira : {e}"
            )

            # On conserve l'ancien token
            pass

    return token_record.access_token


# ============================================================
# VERSION DIRECTE POUR LES ENDPOINTS
# ============================================================

async def get_valid_token_direct(
    db: AsyncSession
) -> str:

    try:

        return await get_valid_access_token(db)

    except Exception as e:

        raise ValueError(
            f"Erreur token Jira: {str(e)}"
        ) from e