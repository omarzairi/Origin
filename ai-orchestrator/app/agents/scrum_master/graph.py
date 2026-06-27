"""LangGraph pour le Scrum Master Agent"""
from typing import Dict, Any
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.agents.scrum_master.schema import ScrumMasterState, SprintPlan


def build_scrum_master_agent() -> CompiledStateGraph:
    """
    Construit le graphe LangGraph pour le Scrum Master Agent.
    
    Nodes:
    - analyze_backlog: Analyse le backlog
    - plan_sprint: Génère le plan de sprint
    
    Flow: START → analyze_backlog → plan_sprint → END
    """
    
    def analyze_backlog(state: ScrumMasterState) -> Dict[str, Any]:
        """
        Analyse le backlog.
        Logique pure: identifie la complexité, les dépendances, etc.
        """
        backlog = state["backlog"]
        
        # Logique métier pure (pas d'appel externe)
        complexity = "simple"
        if len(backlog) > 10:
            complexity = "complexe"
        elif len(backlog) > 5:
            complexity = "moyen"
        
        return {
            "backlog_analysis": {
                "total_tickets": len(backlog),
                "complexity": complexity,
            }
        }
    
    def plan_sprint(state: ScrumMasterState) -> Dict[str, Any]:
        """
        Génère le plan de sprint.
        Logique pure: crée le plan basé sur le backlog et l'objectif.
        """
        tickets = state["backlog"][:5]  # Prend les 5 premiers tickets
        points = len(tickets) * 3       # Estimation simple
        
        # Détection des risques (logique pure)
        risks = []
        if len(tickets) == 0:
            risks.append("Backlog vide, ajouter des tickets")
        if points > 15:
            risks.append("Sprint surchargé, réduire le scope")
        if state["sprint_goal"] == "":
            risks.append("Objectif du sprint non défini")
        
        sprint_plan = SprintPlan(
            org_id=state["org_id"],
            sprint_name=f"Sprint: {state['sprint_goal'][:30]}",
            goal=state["sprint_goal"],
            tickets=tickets,
            estimated_points=points,
            risks=risks,
        )
        
        return {"sprint_plan": sprint_plan}
    
    # Construction du graphe
    graph = StateGraph(ScrumMasterState)
    graph.add_node("analyze_backlog", analyze_backlog)
    graph.add_node("plan_sprint", plan_sprint)
    graph.add_edge(START, "analyze_backlog")
    graph.add_edge("analyze_backlog", "plan_sprint")
    graph.add_edge("plan_sprint", END)
    
    return graph.compile()


def run_scrum_master_agent(
    org_id: str,
    backlog: list[str],
    sprint_goal: str,
) -> SprintPlan:
    """
    Exécute le Scrum Master Agent.
    
    Args:
        org_id: ID de l'organisation
        backlog: Liste des tickets Jira
        sprint_goal: Objectif du sprint
        
    Returns:
        SprintPlan: Plan de sprint généré
    """
    agent = build_scrum_master_agent()
    final = agent.invoke({
        "org_id": org_id,
        "backlog": backlog,
        "sprint_goal": sprint_goal,
        "sprint_plan": None,
    })
    return final["sprint_plan"]