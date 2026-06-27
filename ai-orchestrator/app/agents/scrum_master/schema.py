"""Modèles de données pour le Scrum Master Agent"""
from typing import TypedDict, List, Optional
from pydantic import BaseModel


class SprintPlan(BaseModel):
    """Plan de sprint généré par l'agent"""
    org_id: str
    sprint_name: str
    goal: str
    tickets: List[str]
    estimated_points: int
    risks: List[str]


class ScrumMasterState(TypedDict):
    """État du graphe LangGraph pour le Scrum Master"""
    org_id: str
    backlog: List[str]          # Tickets Jira
    sprint_goal: str             # Objectif du sprint
    sprint_plan: Optional[SprintPlan]