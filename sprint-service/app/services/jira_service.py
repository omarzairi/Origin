import httpx

JIRA_API_BASE = "https://api.atlassian.com/ex/jira"


async def get_cloud_id(access_token: str) -> str:
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            "https://api.atlassian.com/oauth/token/accessible-resources",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        sites = resp.json()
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