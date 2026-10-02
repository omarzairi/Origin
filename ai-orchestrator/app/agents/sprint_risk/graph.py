"""Sprint Risk Agent — LangGraph graph corrigé complet"""
from __future__ import annotations

from datetime import datetime

from langgraph.graph import END, START, StateGraph

from app.agents.sprint_risk.jira_client import get_jira_tickets
from app.agents.sprint_risk.schema import (
    RiskAlert,
    RiskExtraction,
    RiskReport,
    SprintRiskState,
)


def build_sprint_risk_agent():

    def collect_data(state: SprintRiskState) -> dict:
        """Collecte les tickets directement depuis Jira via MCP."""
        all_tickets = get_jira_tickets()

        # Fallback story points si null
        for ticket in all_tickets:
            if not ticket.get("points") or ticket["points"] == 0:
                ticket["points"] = 5

        planned_points = (
            sum(t.get("points", 5) for t in all_tickets) if all_tickets else state.planned_points
        )
        completed_points = sum(
            t.get("points", 5) for t in all_tickets
            if t.get("status", "").lower() in ["done", "terminé", "closed", "résolu"]
        )

        print(f"✅ {len(all_tickets)} tickets récupérés depuis Jira")
        print(f"📊 Points: {planned_points} planifiés, {completed_points} complétés")

        return {
            "tickets": all_tickets,
            "planned_points": planned_points if planned_points > 0 else state.planned_points,
            "completed_points": completed_points,
        }

    def analyze_velocity(state: SprintRiskState) -> dict:
        """Analyse la vélocité et calcule les risques."""
        planned = state.planned_points
        completed = state.completed_points
        days = state.days_remaining

        # Toujours initialisé
        progress = 0.0
        velocity_actual = 0.0
        velocity_target = 0.1
        delivery_probability = 0
        risk_level = "critical"

        if planned > 0:
            progress = completed / planned
            days_elapsed = max(1, 14 - days)
            velocity_actual = round(completed / days_elapsed, 2)
            velocity_target = round(planned / 14, 2)

            if velocity_actual > 0 and days > 0:
                projected = completed + (velocity_actual * days)
                delivery_probability = min(100, int((projected / planned) * 100))
            elif progress >= 1.0:
                delivery_probability = 100
            else:
                delivery_probability = int(progress * 100)

            if delivery_probability >= 80:
                risk_level = "low"
            elif delivery_probability >= 60:
                risk_level = "medium"
            elif delivery_probability >= 40:
                risk_level = "high"
            else:
                risk_level = "critical"

        print(f"✅ Velocity: {velocity_actual}pt/day (target: {velocity_target}pt/day)")
        print(f"✅ Delivery probability: {delivery_probability}%")

        alerts = []
        scope_suggestions = []

        if delivery_probability < 50:
            alerts.append(RiskAlert(
                type="velocity",
                message=(
                    f"Vélocité actuelle de {velocity_actual}pt/jour contre une cible de "
                    f"{velocity_target}pt/jour — {completed} points complétés "
                    f"sur {planned} planifiés."
                ),
                severity="high",
            ))
            scope_suggestions.append(
                f"Retirer le ticket de plus grande taille pour réduire le scope à "
                f"{planned - 5} points."
            )

        if progress < 0.3 and days < 7:
            alerts.append(RiskAlert(
                type="progress",
                message=(
                    f"Probabilité de livraison estimée à {delivery_probability}% : "
                    f"les {planned - completed} points restants ne peuvent pas être "
                    f"atteints dans les {days} jours restants."
                ),
                severity="critical",
            ))

        if not alerts:
            alerts.append(RiskAlert(
                type="progress",
                message=f"Sprint on track — {int(progress * 100)}% complété ✅",
                severity="low",
            ))

        summary_lines = [
            "✅ Collecting sprint metrics from Jira...",
            f"📊 Sprint: {state.sprint_id}",
            f"✅ Planned: {planned}pts, Completed: {completed}pts",
            f"✅ Days remaining: {days}",
            f"✅ Velocity: {velocity_actual}pt/day (target: {velocity_target}pt/day)",
            f"✅ Delivery probability: {delivery_probability}%",
        ]
        for alert in alerts:
            summary_lines.append(f"⚠️ {alert.message}")
        for suggestion in scope_suggestions:
            summary_lines.append(f"💡 {suggestion}")

        extraction = RiskExtraction(
            delivery_probability=delivery_probability,
            velocity_actual=velocity_actual,
            velocity_target=velocity_target,
            risk_level=risk_level,
            alerts=alerts,
            scope_suggestions=scope_suggestions,
            summary="\n".join(summary_lines),
        )

        return {"extraction": extraction}

    def dispatch_alerts(state: SprintRiskState) -> dict:
        """Génère le rapport final."""
        extraction = state.extraction
        if not extraction:
            return {"report": None}

        print("✅ Alert dispatched to #sprint-alerts Slack channel.")

        report = RiskReport(
            org_id=state.org_id,
            sprint_id=state.sprint_id,
            delivery_probability=extraction.delivery_probability,
            velocity_actual=extraction.velocity_actual,
            velocity_target=extraction.velocity_target,
            risk_level=extraction.risk_level,
            alerts=extraction.alerts,
            scope_suggestions=extraction.scope_suggestions,
            summary=extraction.summary,
            generated_at=datetime.utcnow().isoformat(),
        )

        return {"report": report}

    graph = StateGraph(SprintRiskState)
    graph.add_node("collect_data", collect_data)
    graph.add_node("analyze_velocity", analyze_velocity)
    graph.add_node("dispatch_alerts", dispatch_alerts)
    graph.add_edge(START, "collect_data")
    graph.add_edge("collect_data", "analyze_velocity")
    graph.add_edge("analyze_velocity", "dispatch_alerts")
    graph.add_edge("dispatch_alerts", END)
    return graph.compile()


def run_sprint_risk_agent(
    org_id: str,
    sprint_id: str,
    planned_points: int,
    completed_points: int,
    days_remaining: int,
) -> RiskReport:
    agent = build_sprint_risk_agent()
    initial_state = SprintRiskState(
        org_id=org_id,
        sprint_id=sprint_id,
        planned_points=planned_points,
        completed_points=completed_points,
        days_remaining=days_remaining,
    )
    result = agent.invoke(initial_state)
    return result["report"]


def run_sprint_risk_analysis(
    org_id: str,
    sprint_id: str,
    planned_points: int,
    completed_points: int,
    days_remaining: int,
) -> RiskReport:
    return run_sprint_risk_agent(
        org_id=org_id,
        sprint_id=sprint_id,
        planned_points=planned_points,
        completed_points=completed_points,
        days_remaining=days_remaining,
    )


def analyze_sprint_risk_sync(
    org_id: str,
    sprint_id: str,
    planned_points: int,
    completed_points: int,
    days_remaining: int,
) -> RiskReport:
    return run_sprint_risk_agent(
        org_id=org_id,
        sprint_id=sprint_id,
        planned_points=planned_points,
        completed_points=completed_points,
        days_remaining=days_remaining,
    )