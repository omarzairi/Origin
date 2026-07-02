"""Sprint Risk Analyzer — même pattern que MeetingAnalyzer du binôme"""
from typing import Protocol, List
from pydantic import BaseModel
from app.agents.sprint_risk.schema import RiskExtraction, RiskAlert
import os

SPRINT_DURATION_DAYS = int(os.getenv("SPRINT_DURATION_DAYS", 14))


class SprintRiskAnalyzer(Protocol):
    def analyze(
        self,
        planned_points: int,
        completed_points: int,
        days_remaining: int,
        tickets: list[dict],
    ) -> RiskExtraction: ...


class FakeSprintRiskAnalyzer:
    """Analyzer déterministe pour les tests"""

    def __init__(self, extraction: RiskExtraction | None = None):
        self._extraction = extraction or RiskExtraction(
            delivery_probability=75,
            velocity_actual=5.0,
            velocity_target=6.0,
            risk_level="medium",
            alerts=[],
            scope_suggestions=[],
            summary="Test report",
        )
        self.calls: list[dict] = []

    def analyze(self, planned_points, completed_points, days_remaining, tickets) -> RiskExtraction:
        self.calls.append({
            "planned": planned_points,
            "completed": completed_points,
            "days": days_remaining,
        })
        return self._extraction.model_copy(deep=True)


class LLMSprintRiskAnalyzer:
    """Vrai analyzer : utilise Claude via le provider multi-LLM du binôme"""

    _SYSTEM = (
        "You are a Sprint Risk Analyst. Given sprint metrics, calculate: "
        "delivery probability (0-100%), current vs target velocity, risk level, "
        "and generate actionable alerts. "
        "If delivery probability < 70%, suggest tickets to remove from scope."
    )

    def __init__(self, temperature: float = 0.2):
        self._temperature = temperature

    def _model(self):
        from app.llm.provider import get_chat_model
        return get_chat_model(temperature=self._temperature)

    def analyze(
        self,
        planned_points: int,
        completed_points: int,
        days_remaining: int,
        tickets: list[dict],
    ) -> RiskExtraction:
        """Analyse le risque du sprint avec validation des données"""
        
        # Validation des entrées
        planned = max(1, planned_points)
        completed = max(0, completed_points)
        days_remaining = max(1, days_remaining)
        
        # Calculs des métriques
        days_elapsed = max(1, SPRINT_DURATION_DAYS - days_remaining)
        velocity_actual = round(completed / days_elapsed, 1)
        velocity_target = round(planned / SPRINT_DURATION_DAYS, 1)
        remaining_points = max(0, planned - completed)
        
        # Tickets bloqués
        blocked = [t for t in tickets if t.get("blocker")]
        blocked_count = len(blocked)
        
        # Calcul de la vélocité nécessaire pour finir
        velocity_needed = round(remaining_points / days_remaining, 1) if days_remaining > 0 else 99
        
        # Détermination du risque basé sur les métriques
        risk_determination = self._calculate_basic_risk(
            velocity_actual, velocity_target, velocity_needed, blocked_count
        )

        model = self._model().with_structured_output(RiskExtraction)

        prompt = (
            f"{self._SYSTEM}\n\n"
            f"Sprint metrics:\n"
            f"- Planned points: {planned}\n"
            f"- Completed points: {completed}\n"
            f"- Remaining points: {remaining_points}\n"
            f"- Days remaining: {days_remaining}\n"
            f"- Current velocity: {velocity_actual}pt/day\n"
            f"- Target velocity: {velocity_target}pt/day\n"
            f"- Velocity needed: {velocity_needed}pt/day\n"
            f"- Blocked tickets: {blocked_count}\n"
            f"- Total tickets: {len(tickets)}\n"
            f"- Risk determined: {risk_determination['level']}\n\n"
            f"Analyze the risk and generate a detailed report."
        )
        
        try:
            result = model.invoke(prompt)
            # Enrichir avec les métriques calculées
            result.velocity_actual = velocity_actual
            result.velocity_target = velocity_target
            return result
        except Exception as e:
            print(f"❌ Erreur LLM: {e}")
            # Fallback
            return RiskExtraction(
                delivery_probability=risk_determination["probability"],
                velocity_actual=velocity_actual,
                velocity_target=velocity_target,
                risk_level=risk_determination["level"],
                alerts=risk_determination["alerts"],
                scope_suggestions=risk_determination["suggestions"],
                summary=risk_determination["summary"]
            )

    def _calculate_basic_risk(self, velocity_actual, velocity_target, velocity_needed, blocked_count):
        """Calcule le risque basé sur les métriques (fallback si LLM échoue)"""
        alerts = []
        suggestions = []
        
        # Calcul de la probabilité de livraison
        if velocity_actual >= velocity_needed:
            probability = 90
            level = "low"
        elif velocity_actual >= velocity_target:
            probability = 75
            level = "medium"
        else:
            probability = 50
            level = "high"
        
        # Ajustements
        if blocked_count > 0:
            probability -= blocked_count * 5
            alerts.append(RiskAlert(
                type="blocker",
                message=f"{blocked_count} tickets bloqués",
                severity="high"
            ))
        
        if velocity_needed > velocity_target * 1.5:
            probability -= 10
            alerts.append(RiskAlert(
                type="velocity",
                message=f"Vélocité nécessaire trop élevée ({velocity_needed}pt/jour)",
                severity="medium"
            ))
            suggestions.append("Réduire le scope du sprint")
        
        if probability < 60:
            suggestions.append("Prioriser les tickets critiques")
            
        return {
            "level": level,
            "probability": min(max(probability, 0), 100),
            "alerts": alerts,
            "suggestions": suggestions,
            "summary": f"Risque {level} avec {probability}% de probabilité de livraison"
        }