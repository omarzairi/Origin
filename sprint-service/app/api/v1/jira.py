from fastapi import APIRouter, HTTPException
from fastapi.responses import RedirectResponse
import httpx
from app.config import settings

router = APIRouter(tags=["jira-auth"])

JIRA_AUTH_URL = "https://auth.atlassian.com/authorize"
JIRA_TOKEN_URL = "https://auth.atlassian.com/oauth/token"

@router.get("/jira/auth")
async def jira_auth():
    url = (
        f"{JIRA_AUTH_URL}"
        f"?audience=api.atlassian.com"
        f"&client_id={settings.jira_client_id}"
        f"&scope=read%3Ajira-work%20write%3Ajira-work%20read%3Ajira-user"
        f"&redirect_uri={settings.jira_redirect_uri}"
        f"&state=jirainexus_state"
        f"&response_type=code"
        f"&prompt=consent"
    )
    return RedirectResponse(url)

@router.get("/jira/callback")
async def jira_callback(code: str, state: str = None):
    async with httpx.AsyncClient() as client:
        response = await client.post(
            JIRA_TOKEN_URL,
            json={
                "grant_type": "authorization_code",
                "client_id": settings.jira_client_id,
                "client_secret": settings.jira_client_secret,
                "code": code,
                "redirect_uri": settings.jira_redirect_uri,
            }
        )
        if response.status_code != 200:
            raise HTTPException(400, f"Erreur OAuth2 Jira: {response.text}")
        
        tokens = response.json()
        return {
            "access_token": tokens["access_token"],
            "expires_in": tokens.get("expires_in"),
            "message": "Connexion Jira réussie !"
        }

@router.get("/jira/projects")
async def get_jira_projects(access_token: str):
    async with httpx.AsyncClient() as client:
        # D'abord récupérer le cloud ID
        sites_resp = await client.get(
            "https://api.atlassian.com/oauth/token/accessible-resources",
            headers={"Authorization": f"Bearer {access_token}"}
        )
        sites = sites_resp.json()
        if not sites:
            raise HTTPException(404, "Aucun site Jira trouvé")
        
        cloud_id = sites[0]["id"]
        
        # Récupérer les projets
        projects_resp = await client.get(
            f"https://api.atlassian.com/ex/jira/{cloud_id}/rest/api/3/project",
            headers={"Authorization": f"Bearer {access_token}"}
        )
        return projects_resp.json()