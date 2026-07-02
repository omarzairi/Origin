"""Schema pour Sprint Risk Agent"""
from typing import List, Optional, Literal
from pydantic import BaseModel, Field, field_validator


class RiskAlert(BaseModel):
    """Alerte de risque"""
    type: Literal["blocker", "velocity", "quality", "dependency", "progress"] = Field(
        ..., description="Type d'alerte"
    )
    message: str = Field(..., description="Message de l'alerte")
    severity: Literal["low", "medium", "high", "critical"] = Field(
        ..., description="Sévérité: low, medium, high, critical"
    )
    ticket_key: Optional[str] = Field(None, description="Ticket concerné si applicable")


class RiskExtraction(BaseModel):
    """Extraction des risques par le LLM"""
    delivery_probability: int = Field(
        ..., description="Probabilité de livraison (0-100%)", ge=0, le=100
    )
    velocity_actual: float = Field(..., description="Vélocité actuelle (points/jour)")
    velocity_target: float = Field(..., description="Vélocité cible (points/jour)")
    risk_level: Literal["low", "medium", "high", "critical"] = Field(
        ..., description="Niveau de risque"
    )
    alerts: List[RiskAlert] = Field(default_factory=list, description="Alertes détectées")
    scope_suggestions: List[str] = Field(
        default_factory=list, description="Suggestions d'ajustement de scope"
    )
    summary: str = Field(..., description="Résumé de l'analyse")

    @field_validator("delivery_probability")
    @classmethod
    def validate_probability(cls, v: int) -> int:
        """Valide que la probabilité est entre 0 et 100"""
        return max(0, min(100, v))


class RiskReport(BaseModel):
    """Rapport final de risque"""
    org_id: str = Field(..., description="ID de l'organisation")
    sprint_id: str = Field(..., description="ID du sprint")
    delivery_probability: int = Field(..., description="Probabilité de livraison (0-100%)")
    velocity_actual: float = Field(..., description="Vélocité actuelle (points/jour)")
    velocity_target: float = Field(..., description="Vélocité cible (points/jour)")
    risk_level: Literal["low", "medium", "high", "critical"] = Field(
        ..., description="Niveau de risque"
    )
    alerts: List[RiskAlert] = Field(default_factory=list, description="Alertes détectées")
    scope_suggestions: List[str] = Field(
        default_factory=list, description="Suggestions d'ajustement de scope"
    )
    summary: str = Field(..., description="Résumé de l'analyse")
    generated_at: Optional[str] = Field(None, description="Date de génération")


class SprintRiskState(BaseModel):
    """État du LangGraph"""
    org_id: str = Field(..., description="ID de l'organisation")
    sprint_id: str = Field(..., description="ID du sprint")
    planned_points: int = Field(..., description="Points planifiés")
    completed_points: int = Field(0, description="Points complétés")
    days_remaining: int = Field(14, description="Jours restants")
    tickets: List[dict] = Field(default_factory=list, description="Tickets du sprint")
    extraction: Optional[RiskExtraction] = Field(None, description="Extraction des risques")
    report: Optional[RiskReport] = Field(None, description="Rapport final")
    error: Optional[str] = Field(None, description="Erreur éventuelle")