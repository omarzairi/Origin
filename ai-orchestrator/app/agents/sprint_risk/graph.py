"""LangGraph pour le Sprint Risk Agent — avec LLM via provider du binôme"""
from typing import Dict, Any, List, Optional
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
import httpx
import os
from functools import lru_cache
from datetime import datetime

from app.agents.sprint_risk.schema import SprintRiskState, RiskReport, RiskExtraction
from app.agents.sprint_risk.analyzer import SprintRiskAnalyzer, LLMSprintRiskAnalyzer
from app.agents.sprint_risk.jira_client import (
    get_ticket_keys_for_sprint,
    get_ticket_details_from_jira,
)

JIRA_API_URL = os.getenv("JIRA_API_URL", "http://host.docker.internal:8001")
SPRINT_DURATION_DAYS = int(os.getenv("SPRINT_DURATION_DAYS", 14))


@lru_cache(maxsize=100)
def get_jira_tickets():
    """Récupère tous les tickets Jira (fallback)"""
    try:
        resp = httpx.get(
            f"{JIRA_API_URL}/api/v1/mcp/jira/get_board",
            timeout=15.0,
        )
        resp.raise_for_status()
        data = resp.json()
        tickets = []
        for project in data.get("projects", []):
            for issue in project.get("issues", []):
                tickets.append({
                    "key": issue.get("key"),
                    "title": issue.get("fields", {}).get("summary", ""),
                    "status": issue.get("fields", {}).get("status", {}).get("statusCategory", {}).get("key", "new"),
                    "blocker": False,
                    "points": issue.get("fields", {}).get("customfield_10016", 0),
                })
        print(f"✅ {len(tickets)} tickets chargés (fallback)")
        return tickets
    except Exception as e:
        print(f"⚠️ Erreur fallback: {e}")
        return []


def build_sprint_risk_agent(analyzer: SprintRiskAnalyzer) -> CompiledStateGraph:
    """Flow: START → collect_data → analyze_risk → assemble → END"""

    def collect_data(state: SprintRiskState) -> Dict[str, Any]:
        ticket_keys = get_ticket_keys_for_sprint(state.sprint_id)
        if not ticket_keys:
            print(f"⚠️ Aucun ticket lié au sprint {state.sprint_id}")
            return {
                "tickets": [],
                "planned_points": state.planned_points or 30,
                "completed_points": state.completed_points or 0,
                "days_remaining": state.days_remaining or 14,
            }

        # Récupérer tous les tickets et filtrer
        all_tickets = get_jira_tickets()
        tickets = [t for t in all_tickets if t.get("key") in ticket_keys]

        # ✅ FALLBACK : forcer les points à 5 si manquants
        for ticket in tickets:
            if not ticket.get("points") or ticket["points"] == 0:
                ticket["points"] = 5

        planned_points = sum(t.get("points", 5) for t in tickets)
        completed_points = sum(t.get("points", 5) for t in tickets if t.get("status") == "done")

        print(f"✅ {len(tickets)} tickets récupérés (fallback points: 5 si manquant)")
        print(f"📊 Points: {planned_points} planifiés, {completed_points} complétés")

        return {
            "tickets": tickets,
            "planned_points": planned_points,
            "completed_points": completed_points,
            "days_remaining": state.days_remaining or 14,
        }

    def analyze_risk(state: SprintRiskState) -> Dict[str, Any]:
        planned = max(1, state.planned_points)
        completed = max(0, state.completed_points)
        days_remaining = max(1, state.days_remaining)
        extraction = analyzer.analyze(
            planned_points=planned,
            completed_points=completed,
            days_remaining=days_remaining,
            tickets=state.tickets,
        )
        return {"extraction": extraction}

    def assemble(state: SprintRiskState) -> Dict[str, Any]:
        ext = state.extraction
        if ext is None:
            ext = RiskExtraction(
                delivery_probability=50,
                velocity_actual=0,
                velocity_target=0,
                risk_level="unknown",
                alerts=[],
                scope_suggestions=[],
                summary="Analyse non disponible"
            )
        report = RiskReport(
            org_id=state.org_id,
            sprint_id=state.sprint_id,
            delivery_probability=min(max(ext.delivery_probability, 0), 100),
            velocity_actual=ext.velocity_actual,
            velocity_target=ext.velocity_target,
            risk_level=ext.risk_level,
            alerts=ext.alerts,
            scope_suggestions=ext.scope_suggestions,
            summary=ext.summary,
            generated_at=datetime.now().isoformat(),
        )
        return {"report": report}

    graph = StateGraph(SprintRiskState)
    graph.add_node("collect_data", collect_data)
    graph.add_node("analyze_risk", analyze_risk)
    graph.add_node("assemble", assemble)
    graph.add_edge(START, "collect_data")
    graph.add_edge("collect_data", "analyze_risk")
    graph.add_edge("analyze_risk", "assemble")
    graph.add_edge("assemble", END)
    return graph.compile()


def run_sprint_risk_agent(
    org_id: str,
    sprint_id: str,
    planned_points: Optional[int] = None,
    completed_points: Optional[int] = None,
    days_remaining: Optional[int] = None,
) -> Optional[RiskReport]:
    try:
        # Si les points ne sont pas donnés, on les calcule via sprint_tickets
        if planned_points is None or completed_points is None or days_remaining is None:
            ticket_keys = get_ticket_keys_for_sprint(sprint_id)
            if ticket_keys:
                all_tickets = get_jira_tickets()
                tickets = [t for t in all_tickets if t.get("key") in ticket_keys]
                # ✅ Appliquer le même fallback
                for ticket in tickets:
                    if not ticket.get("points") or ticket["points"] == 0:
                        ticket["points"] = 5
                planned_points = sum(t.get("points", 5) for t in tickets)
                completed_points = sum(t.get("points", 5) for t in tickets if t.get("status") == "done")
                days_remaining = days_remaining or 14
                print(f"📊 Données depuis sprint_tickets: {planned_points}pts, {completed_points}pts complétés")
            else:
                planned_points = planned_points or 30
                completed_points = completed_points or 0
                days_remaining = days_remaining or 14
                print("⚠️ Utilisation des valeurs par défaut (aucun ticket lié)")

        analyzer = LLMSprintRiskAnalyzer()
        agent = build_sprint_risk_agent(analyzer)
        final = agent.invoke({
            "org_id": org_id,
            "sprint_id": sprint_id,
            "planned_points": planned_points,
            "completed_points": completed_points,
            "days_remaining": days_remaining,
            "tickets": [],
            "extraction": None,
            "report": None,
            "error": None,
        })
        return final.get("report")
    except Exception as e:
        print(f"❌ Erreur execution agent: {e}")
        return None


def run_sprint_risk_analysis(org_id: str, sprint_id: str, planned_points=None, completed_points=None, days_remaining=None):
    return run_sprint_risk_agent(org_id, sprint_id, planned_points, completed_points, days_remaining)


def analyze_sprint_risk_sync(org_id: str, sprint_id: str, planned_points=None, completed_points=None, days_remaining=None):
    return run_sprint_risk_agent(org_id, sprint_id, planned_points, completed_points, days_remaining)