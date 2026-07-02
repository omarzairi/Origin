# app/agents/sprint_risk/jira_client.py
import httpx
import os
from typing import Optional, Dict, Any, List

JIRA_API_URL = os.getenv("JIRA_API_URL", "http://host.docker.internal:8001")
SPRINT_SERVICE_URL = os.getenv("SPRINT_SERVICE_URL", "http://origin-sprint-service-1:8001")


# ── Fonctions existantes (pour compatibilité) ──────────────────────────────

def get_jira_sprint_data(org_id: str, sprint_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """
    Récupère les données d'un sprint depuis Jira (synchrone, pour compatibilité).
    Si sprint_id est None, récupère le sprint actif.
    """
    try:
        if sprint_id:
            url = f"{JIRA_API_URL}/api/v1/mcp/jira/get_sprint/{sprint_id}"
        else:
            url = f"{JIRA_API_URL}/api/v1/mcp/jira/get_active_sprint"
        
        resp = httpx.get(url, params={"org_id": org_id}, timeout=15.0)
        resp.raise_for_status()
        data = resp.json()
        
        tickets = []
        for issue in data.get("issues", []):
            fields = issue.get("fields", {})
            status = fields.get("status", {}).get("statusCategory", {}).get("key", "new")
            tickets.append({
                "key": issue.get("key"),
                "title": fields.get("summary", ""),
                "status": status,
                "points": fields.get("customfield_10016", 0),
                "assignee": fields.get("assignee", {}).get("displayName"),
                "blocker": status in ["blocked", "in_review", "waiting"],
            })
        
        return {
            "sprint_id": data.get("id", sprint_id or "unknown"),
            "name": data.get("name", "Sprint inconnu"),
            "planned_points": sum(t.get("points", 0) for t in tickets),
            "completed_points": sum(t.get("points", 0) for t in tickets if t["status"] == "done"),
            "days_remaining": data.get("days_remaining", 14),
            "tickets": tickets,
            "start_date": data.get("start_date"),
            "end_date": data.get("end_date"),
            "goal": data.get("goal", ""),
        }
        
    except httpx.TimeoutException:
        print("⏱️ Timeout Jira")
        return None
    except httpx.HTTPStatusError as e:
        print(f"❌ Erreur HTTP Jira: {e.response.status_code}")
        return None
    except Exception as e:
        print(f"⚠️ Erreur récupération sprint Jira: {e}")
        return None


# ── Nouvelles fonctions pour utiliser la table sprint_tickets via HTTP ──

def get_active_sprint_from_origin(org_id: str) -> Optional[Dict[str, Any]]:
    """
    Récupère le sprint actif en appelant le sprint-service.
    Retourne le sprint complet (id, name, planned_points, start_date, end_date, days_remaining, etc.)
    """
    try:
        resp = httpx.get(f"{SPRINT_SERVICE_URL}/api/v1/sprints/active?org_id={org_id}", timeout=10.0)
        if resp.status_code == 200:
            return resp.json()
        else:
            print(f"⚠️ Erreur récupération sprint actif: {resp.status_code}")
            return None
    except Exception as e:
        print(f"⚠️ Erreur: {e}")
        return None


def get_ticket_keys_for_sprint(sprint_id: str) -> List[str]:
    """
    Récupère les clés des tickets liés à un sprint via la table sprint_tickets.
    Appelle le sprint-service.
    """
    try:
        url = f"{SPRINT_SERVICE_URL}/api/v1/sprint_tickets/{sprint_id}"
        resp = httpx.get(url, timeout=10.0)
        if resp.status_code == 200:
            data = resp.json()
            return data.get("ticket_keys", [])
        else:
            print(f"⚠️ Erreur récupération tickets pour sprint {sprint_id}: {resp.status_code}")
            return []
    except Exception as e:
        print(f"⚠️ Erreur: {e}")
        return []


def get_ticket_details_from_jira(ticket_key: str, org_id: str) -> Optional[Dict[str, Any]]:
    """
    Récupère les détails d'un ticket depuis Jira via sa clé (ex: KAN-34).
    Retourne un dict avec key, title, status, points, assignee, blocker.
    """
    try:
        url = f"{JIRA_API_URL}/api/v1/mcp/jira/get_ticket/{ticket_key}"
        resp = httpx.get(url, params={"org_id": org_id}, timeout=10.0)
        if resp.status_code == 200:
            issue = resp.json()
            fields = issue.get("fields", {})
            status = fields.get("status", {}).get("statusCategory", {}).get("key", "new")
            return {
                "key": issue.get("key"),
                "title": fields.get("summary", ""),
                "status": status,
                "points": fields.get("customfield_10016", 0),
                "assignee": fields.get("assignee", {}).get("displayName"),
                "blocker": status in ["blocked", "in_review", "waiting"],
            }
        else:
            print(f"⚠️ Erreur récupération ticket {ticket_key}: {resp.status_code}")
            return None
    except Exception as e:
        print(f"⚠️ Erreur pour {ticket_key}: {e}")
        return None