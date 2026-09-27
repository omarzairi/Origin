"""Jira client pour Sprint Risk Agent — lit depuis PostgreSQL et Jira API"""
from __future__ import annotations

import os
from typing import Any

import httpx

SPRINT_SERVICE_URL = os.getenv("SPRINT_SERVICE_URL", "http://sprint-service:8001")
MCP_URL = os.getenv("MCP_GATEWAY_BASE_URL", "http://sprint-service:8001/api/v1/mcp/jira")


def get_active_sprint_from_origin(org_id: str = "default") -> dict | None:
    """Récupère le sprint actif depuis le sprint-service."""
    try:
        resp = httpx.get(
            f"{SPRINT_SERVICE_URL}/api/v1/mcp/sprints/get_active_sprint",
            params={"org_id": org_id},
            timeout=10.0,
        )
        if resp.status_code == 200:
            data = resp.json()
            # Calcul des jours restants
            from datetime import datetime, date
            end_date_str = data.get("end_date")
            if end_date_str and end_date_str != "None":
                try:
                    end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
                    days_remaining = max(0, (end_date - date.today()).days)
                except Exception:
                    days_remaining = 14
            else:
                days_remaining = 14
            data["days_remaining"] = days_remaining
            return data
        return None
    except Exception as e:
        print(f"❌ Erreur get_active_sprint: {e}")
        return None


def get_ticket_keys_for_sprint(sprint_id: str) -> list[str]:
    """Récupère les tickets depuis Jira directement via MCP board."""
    try:
        resp = httpx.get(
            f"{MCP_URL}/get_board",
            timeout=15.0,
        )
        if resp.status_code == 200:
            data = resp.json()
            keys = []
            for project in data.get("projects", []):
                for issue in project.get("issues", []):
                    keys.append(issue.get("key"))
            return keys
        return []
    except Exception as e:
        print(f"❌ Erreur get_ticket_keys: {e}")
        return []

def get_jira_tickets() -> list[dict]:
    """Récupère les tickets Jira via le MCP board."""
    try:
        resp = httpx.get(
            f"{MCP_URL}/get_board",
            timeout=15.0,
        )
        if resp.status_code == 200:
            data = resp.json()
            tickets = []
            for project in data.get("projects", []):
                for issue in project.get("issues", []):
                    fields = issue.get("fields") or {}
                    status = fields.get("status") or {}
                    priority = fields.get("priority") or {}
                    tickets.append({
                        "key": issue.get("key"),
                        "title": fields.get("summary", ""),
                        "status": status.get("name", ""),
                        "points": fields.get("customfield_10016") or 0,
                        "priority": priority.get("name", "medium"),
                    })
            return tickets
        return []
    except Exception as e:
        print(f"❌ Erreur get_jira_tickets: {e}")
        return []


def get_ticket_details(ticket_key: str) -> dict:
    """Récupère les détails d'un ticket spécifique."""
    try:
        tickets = get_jira_tickets()
        for t in tickets:
            if t.get("key") == ticket_key:
                return t
        return {}
    except Exception as e:
        print(f"❌ Erreur get_ticket_details: {e}")
        return {}