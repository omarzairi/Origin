"""LangGraph pour le Sprint Risk Agent"""
from typing import Dict, Any
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.agents.sprint_risk.schema import SprintRiskState, RiskReport


def build_sprint_risk_agent() -> CompiledStateGraph:
    """
    Construit le graphe LangGraph pour le Sprint Risk Agent.
    
    Nodes:
    - collect_data: Valide les données
    - analyze_velocity: Analyse la vélocité et calcule le risque
    
    Flow: START → collect_data → analyze_velocity → END
    """
    
    def collect_data(state: SprintRiskState) -> Dict[str, Any]:
        """
        Valide et prépare les données.
        Logique pure: vérifie la cohérence des données.
        """
        # Validation des données
        if state["planned_points"] == 0:
            return {"error": "planned_points ne peut pas être 0"}
        
        if state["days_remaining"] < 0:
            return {"error": "days_remaining ne peut pas être négatif"}
        
        return {"data_valid": True}
    
    def analyze_velocity(state: SprintRiskState) -> Dict[str, Any]:
        """
        Analyse la vélocité et calcule le risque.
        Logique pure: tous les calculs sont métier.
        """
        planned = state["planned_points"]
        completed = state["completed_points"]
        days = state["days_remaining"]
        
        # Calcul de la probabilité de livraison
        if planned == 0:
            probability = 0.0
        else:
            progress = completed / planned
            # Facteur temps: plus de jours restants = plus de chance
            time_factor = min(days * 0.05, 0.3)
            probability = min(progress + time_factor, 1.0)
        
        # Détermination du niveau de risque
        if probability < 0.4:
            risk_level = "critical"
        elif probability < 0.6:
            risk_level = "high"
        elif probability < 0.8:
            risk_level = "medium"
        else:
            risk_level = "low"
        
        # Analyse des raisons
        reasons = []
        suggestions = []
        
        if progress < 0.3 and days < 3:
            reasons.append("Vélocité très faible et temps restant insuffisant")
            suggestions.append("Retirer les tickets de faible priorité")
            suggestions.append("Ajouter des ressources d'urgence")
        
        if progress < 0.5 and days < 5:
            reasons.append("Avancement insuffisant pour la date de livraison")
            suggestions.append("Revoir les estimations des tickets restants")
            suggestions.append("Prioriser les tickets les plus critiques")
        
        if planned > 30:
            reasons.append("Sprint surchargé (trop de points)")
            suggestions.append("Réduire le scope du sprint de 20%")
        
        if completed == 0 and days > 0:
            reasons.append("Aucun ticket complété")
            suggestions.append("Vérifier les bloqueurs avec l'équipe")
        
        # Si tout va bien, un peu de positif
        if not reasons:
            reasons.append("Bonnes performances de l'équipe")
            suggestions.append("Continuer sur cette lancée")
        
        risk_report = RiskReport(
            org_id=state["org_id"],
            sprint_id=state["sprint_id"],
            risk_level=risk_level,
            completion_probability=round(probability, 2),
            reasons=reasons[:3],  # Limiter à 3 raisons
            suggestions=suggestions[:3],  # Limiter à 3 suggestions
        )
        
        return {"risk_report": risk_report}
    
    # Construction du graphe
    graph = StateGraph(SprintRiskState)
    graph.add_node("collect_data", collect_data)
    graph.add_node("analyze_velocity", analyze_velocity)
    graph.add_edge(START, "collect_data")
    graph.add_edge("collect_data", "analyze_velocity")
    graph.add_edge("analyze_velocity", END)
    
    return graph.compile()


def run_sprint_risk_agent(
    org_id: str,
    sprint_id: str,
    planned_points: int,
    completed_points: int,
    days_remaining: int,
) -> RiskReport:
    """
    Exécute le Sprint Risk Agent.
    
    Args:
        org_id: ID de l'organisation
        sprint_id: ID du sprint
        planned_points: Points prévus
        completed_points: Points complétés
        days_remaining: Jours restants
        
    Returns:
        RiskReport: Rapport de risque généré
    """
    agent = build_sprint_risk_agent()
    final = agent.invoke({
        "org_id": org_id,
        "sprint_id": sprint_id,
        "planned_points": planned_points,
        "completed_points": completed_points,
        "days_remaining": days_remaining,
        "risk_report": None,
    })
    return final["risk_report"]