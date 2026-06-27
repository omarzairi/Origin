"""Modèles de données pour le Sprint Risk Agent"""
from typing import TypedDict, List, Optional
from pydantic import BaseModel


class RiskReport(BaseModel):
    """Rapport de risque généré par l'agent"""
    org_id: str
    sprint_id: str
    risk_level: str          # "critical", "high", "medium", "low"
    completion_probability: float  # 0.0 - 1.0
    reasons: List[str]
    suggestions: List[str]


class SprintRiskState(TypedDict):
    """État du graphe LangGraph pour le Sprint Risk"""
    org_id: str
    sprint_id: str
    planned_points: int      # Points prévus
    completed_points: int    # Points complétés
    days_remaining: int      # Jours restants
    risk_report: Optional[RiskReport]