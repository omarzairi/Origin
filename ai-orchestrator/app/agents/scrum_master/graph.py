from __future__ import annotations

import os
from typing import TYPE_CHECKING

import httpx
from langgraph.graph import END, START, StateGraph

from app.agents.scrum_master.schema import SprintPlan
from app.agents.scrum_master.state import ScrumMasterState

if TYPE_CHECKING:
    from app.agents.scrum_master.planner import (
        LLMReviewSummaryGenerator,
        LLMScrumMasterPlanner,
        LLMStandupAnalyzer,
    )


# ============================================================================
# CONFIGURATION
# ============================================================================

MCP_URL = os.getenv(
    "MCP_GATEWAY_BASE_URL",
    "http://sprint-service:8001/api/v1/mcp/jira",
)

SPRINT_SERVICE_URL = os.getenv(
    "SPRINT_SERVICE_URL",
    "http://sprint-service:8001",
)

PROJECT_KEY = os.getenv(
    "JIRA_PROJECT_KEY",
    "SCRUM",
)


# ============================================================================
# JIRA
# ============================================================================

def create_jira_ticket(
    title: str,
    description: str = "",
    ticket_type: str = "Task",
    priority: str = "medium",
    points: int = 0,
) -> dict:
    """
    Crée un ticket dans Jira via le MCP Gateway.
    """

    try:
        resp = httpx.post(
            f"{MCP_URL}/create_ticket",
            json={
                "project_key": PROJECT_KEY,
                "title": title,
                "description": description,
                "ticket_type": ticket_type,
                "story_points": points,
            },
            timeout=15.0,
        )

        if resp.status_code == 200:
            data = resp.json()

            print(
                f"✅ Ticket Jira créé: {data.get('key', 'UNKNOWN')}"
            )

            return data

        print(
            f"❌ Erreur création Jira: "
            f"{resp.status_code} - {resp.text}"
        )

        return {
            "error": f"Erreur {resp.status_code}: {resp.text}"
        }

    except Exception as e:
        print(f"❌ Exception création Jira: {e}")

        return {
            "error": str(e)
        }


# ============================================================================
# SPRINT TICKETS
# ============================================================================

def link_ticket_to_sprint(
    sprint_id: str,
    ticket_key: str,
) -> dict:
    """
    Lie un ticket Jira à un sprint dans la table sprint_tickets.
    """

    if not sprint_id:
        return {
            "error": "sprint_id absent"
        }

    if not ticket_key:
        return {
            "error": "ticket_key absent"
        }

    try:
        resp = httpx.post(
            f"{SPRINT_SERVICE_URL}/api/v1/sprint_tickets/",
            json={
                "sprint_id": sprint_id,
                "ticket_key": ticket_key,
            },
            timeout=10.0,
        )

        if resp.status_code in (200, 201):
            print(
                f"🔗 Ticket {ticket_key} lié au sprint {sprint_id}"
            )

            return resp.json()

        print(
            f"❌ Impossible de lier le ticket {ticket_key} "
            f"au sprint {sprint_id}: "
            f"HTTP {resp.status_code} - {resp.text}"
        )

        return {
            "error": (
                f"HTTP {resp.status_code}: "
                f"{resp.text}"
            )
        }

    except Exception as e:
        print(
            f"❌ Exception liaison "
            f"{ticket_key} → {sprint_id}: {e}"
        )

        return {
            "error": str(e)
        }


# ============================================================================
# SCRUM MASTER AGENT
# ============================================================================

def build_scrum_master_agent(
    planner: "LLMScrumMasterPlanner",
):

    def fetch_backlog(
        state: ScrumMasterState,
    ) -> dict:
        return {
            "backlog": state["backlog"]
        }

    def plan_sprint(
        state: ScrumMasterState,
    ) -> dict:

        result = planner.plan(
            org_id=state["org_id"],
            backlog=state["backlog"],
            sprint_goal=state["sprint_goal"],
        )

        needs_approval = len(result.tickets) > 20

        return {
            "sprint_plan": result,
            "approval_status": (
                "pending_approval"
                if needs_approval
                else "auto_approved"
            ),
            "approval_reason": (
                "Plus de 20 tickets — validation humaine requise"
                if needs_approval
                else None
            ),
        }

    def check_approval(
        state: ScrumMasterState,
    ) -> str:

        if state["approval_status"] == "auto_approved":
            return "create_tickets"

        return END

    def create_tickets(
        state: ScrumMasterState,
    ) -> dict:

        sprint_plan = state.get("sprint_plan")

        if not sprint_plan:
            return {
                "created_tickets": [],
                "creation_errors": [
                    "Pas de plan de sprint"
                ],
            }

        sprint_id = state.get("sprint_id")

        if not sprint_id:
            return {
                "created_tickets": [],
                "creation_errors": [
                    "sprint_id absent du ScrumMasterState"
                ],
            }

        created = []
        errors = []

        print(
            f"🚀 Création des tickets pour le sprint "
            f"{sprint_id}"
        )

        for ticket in sprint_plan.ticket_details:

            # ---------------------------------------------------------------
            # 1. Créer le ticket Jira
            # ---------------------------------------------------------------

            result = create_jira_ticket(
                title=ticket.title,
                description=ticket.description,
                ticket_type=ticket.type,
                priority=ticket.priority,
                points=ticket.points,
            )

            ticket_key = result.get("key")

            if not ticket_key:
                errors.append(
                    f"Erreur création pour {ticket.title}: "
                    f"{result.get('error', 'Erreur inconnue')}"
                )
                continue

            created.append(ticket_key)

            # ---------------------------------------------------------------
            # 2. Lier le ticket au sprint
            # ---------------------------------------------------------------

            link_result = link_ticket_to_sprint(
                sprint_id=sprint_id,
                ticket_key=ticket_key,
            )

            if link_result.get("error"):
                errors.append(
                    f"Ticket {ticket_key} créé mais "
                    f"non lié au sprint: "
                    f"{link_result['error']}"
                )

        print(
            f"📊 Résultat création sprint {sprint_id}: "
            f"{len(created)} tickets créés, "
            f"{len(errors)} erreurs"
        )

        return {
            "created_tickets": created,
            "creation_errors": errors,
        }

    graph = StateGraph(ScrumMasterState)

    graph.add_node(
        "fetch_backlog",
        fetch_backlog,
    )

    graph.add_node(
        "plan_sprint",
        plan_sprint,
    )

    graph.add_node(
        "create_tickets",
        create_tickets,
    )

    graph.add_edge(
        START,
        "fetch_backlog",
    )

    graph.add_edge(
        "fetch_backlog",
        "plan_sprint",
    )

    graph.add_conditional_edges(
        "plan_sprint",
        check_approval,
        {
            "create_tickets": "create_tickets",
            END: END,
        },
    )

    graph.add_edge(
        "create_tickets",
        END,
    )

    return graph.compile()


# ============================================================================
# RUN SCRUM MASTER
# ============================================================================

def run_scrum_master_agent(
    planner: "LLMScrumMasterPlanner",
    org_id: str,
    sprint_id: str,
    backlog: list[str],
    sprint_goal: str,
) -> dict:

    agent = build_scrum_master_agent(planner)

    result = agent.invoke(
        {
            "org_id": org_id,
            "sprint_id": sprint_id,
            "backlog": backlog,
            "sprint_goal": sprint_goal,
            "sprint_plan": None,
            "approval_status": "pending",
            "approval_reason": None,
            "created_tickets": [],
            "creation_errors": [],
            "standup_messages": [],
            "blockers": [],
            "review_summary": None,
            "sprint_tickets_summary": [],
        }
    )

    return result


# ============================================================================
# RESUME AFTER APPROVAL
# ============================================================================

def resume_after_approval(
    planner: "LLMScrumMasterPlanner",
    org_id: str,
    sprint_id: str,
    sprint_plan: SprintPlan,
    approved: bool,
) -> dict:

    if not approved:
        return {
            "approval_status": "rejected",
            "created_tickets": [],
            "creation_errors": [],
        }

    if not sprint_id:
        return {
            "approval_status": "approved",
            "created_tickets": [],
            "creation_errors": [
                "sprint_id absent"
            ],
        }

    created = []
    errors = []

    for ticket in sprint_plan.ticket_details:

        # -------------------------------------------------------------------
        # 1. Création Jira
        # -------------------------------------------------------------------

        result = create_jira_ticket(
            title=ticket.title,
            description=ticket.description,
            ticket_type=ticket.type,
            priority=ticket.priority,
            points=ticket.points,
        )

        ticket_key = result.get("key")

        if not ticket_key:
            errors.append(
                f"Erreur création pour {ticket.title}: "
                f"{result.get('error', 'Erreur inconnue')}"
            )
            continue

        created.append(ticket_key)

        # -------------------------------------------------------------------
        # 2. Liaison sprint
        # -------------------------------------------------------------------

        link_result = link_ticket_to_sprint(
            sprint_id=sprint_id,
            ticket_key=ticket_key,
        )

        if link_result.get("error"):
            errors.append(
                f"Ticket {ticket_key} créé mais "
                f"non lié au sprint: "
                f"{link_result['error']}"
            )

    return {
        "approval_status": "approved",
        "created_tickets": created,
        "creation_errors": errors,
    }


# ============================================================================
# STANDUP AGENT
# ============================================================================

def build_standup_agent(
    analyzer: "LLMStandupAnalyzer",
):

    def analyze_standup_node(
        state: ScrumMasterState,
    ) -> dict:

        messages = state.get(
            "standup_messages",
            [],
        )

        if not messages:
            return {
                "blockers": [],
                "review_summary": (
                    "Aucun message fourni."
                ),
            }

        analysis = analyzer.analyze(messages)

        blockers = []

        for b in analysis.blockers:

            if hasattr(b, "model_dump"):
                blockers.append(
                    b.model_dump()
                )

            elif isinstance(b, dict):
                blockers.append(b)

            else:
                blockers.append(
                    {
                        "title": str(b),
                        "description": "",
                    }
                )

        summary = {
            "accomplishments": analysis.accomplishments,
            "blockers": blockers,
            "actions": analysis.actions,
            "summary": analysis.summary,
        }

        return {
            "blockers": blockers,
            "review_summary": summary,
        }

    def create_blocker_tickets(
        state: ScrumMasterState,
    ) -> dict:

        blockers = state.get(
            "blockers",
            [],
        )

        created = []
        errors = []

        for blocker in blockers:

            title = (
                blocker.get(
                    "title",
                    str(blocker),
                )
                if isinstance(blocker, dict)
                else str(blocker)
            )

            description = (
                blocker.get(
                    "description",
                    "",
                )
                if isinstance(blocker, dict)
                else ""
            )

            result = create_jira_ticket(
                title=f"[BLOCKER] {title}",
                description=description,
                ticket_type="Task",
                priority="high",
            )

            if result.get("key"):
                created.append(
                    result["key"]
                )
            else:
                errors.append(
                    f"Erreur pour {title}"
                )

        return {
            "created_tickets": created,
            "creation_errors": errors,
        }

    graph = StateGraph(ScrumMasterState)

    graph.add_node(
        "analyze_standup",
        analyze_standup_node,
    )

    graph.add_node(
        "create_blocker_tickets",
        create_blocker_tickets,
    )

    graph.add_edge(
        START,
        "analyze_standup",
    )

    graph.add_edge(
        "analyze_standup",
        "create_blocker_tickets",
    )

    graph.add_edge(
        "create_blocker_tickets",
        END,
    )

    return graph.compile()


# ============================================================================
# RUN STANDUP
# ============================================================================

def run_standup_analysis(
    analyzer: "LLMStandupAnalyzer",
    org_id: str,
    messages: list[str],
) -> dict:

    agent = build_standup_agent(analyzer)

    result = agent.invoke(
        {
            "org_id": org_id,
            "sprint_id": "",
            "backlog": [],
            "sprint_goal": "",
            "sprint_plan": None,
            "approval_status": "pending",
            "approval_reason": None,
            "created_tickets": [],
            "creation_errors": [],
            "standup_messages": messages,
            "blockers": [],
            "review_summary": None,
            "sprint_tickets_summary": [],
        }
    )

    return {
        "status": "success",
        "analysis": result.get(
            "review_summary"
        ),
        "blockers": result.get(
            "blockers",
            [],
        ),
        "blockers_created": len(
            result.get(
                "created_tickets",
                [],
            )
        ),
        "created_blockers": result.get(
            "created_tickets",
            [],
        ),
        "creation_errors": result.get(
            "creation_errors",
            [],
        ),
    }


# ============================================================================
# REVIEW SUMMARY AGENT
# ============================================================================

def build_review_summary_agent(
    generator: "LLMReviewSummaryGenerator",
    knowledge_search=None,
):

    def fetch_history(
        state: ScrumMasterState,
    ) -> dict:
        return state

    def generate_summary(
        state: ScrumMasterState,
    ) -> dict:

        summary = generator.generate(
            org_id=state["org_id"],
            sprint_id=state.get(
                "sprint_id",
                "",
            ),
            sprint_name=state.get(
                "sprint_name",
                "",
            ),
            sprint_goal=state["sprint_goal"],
            planned_points=state.get(
                "planned_points",
                0,
            ),
            completed_points=state.get(
                "completed_points",
                0,
            ),
            sprint_tickets_summary=state.get(
                "sprint_tickets_summary",
                [],
            ),
        )

        return {
            "review_summary": summary
        }

    graph = StateGraph(ScrumMasterState)

    graph.add_node(
        "fetch_history",
        fetch_history,
    )

    graph.add_node(
        "generate_summary",
        generate_summary,
    )

    graph.add_edge(
        START,
        "fetch_history",
    )

    graph.add_edge(
        "fetch_history",
        "generate_summary",
    )

    graph.add_edge(
        "generate_summary",
        END,
    )

    return graph.compile()


# ============================================================================
# RUN REVIEW SUMMARY
# ============================================================================

def run_review_summary(
    generator: "LLMReviewSummaryGenerator",
    org_id: str,
    sprint_id: str,
    sprint_name: str,
    sprint_goal: str,
    planned_points: int,
    completed_points: int,
    sprint_tickets_summary: list[dict],
    knowledge_search=None,
):

    agent = build_review_summary_agent(
        generator,
        knowledge_search,
    )

    result = agent.invoke(
        {
            "org_id": org_id,
            "sprint_id": sprint_id,
            "sprint_name": sprint_name,
            "sprint_goal": sprint_goal,
            "planned_points": planned_points,
            "completed_points": completed_points,
            "sprint_tickets_summary": sprint_tickets_summary,
            "backlog": [],
            "sprint_plan": None,
            "approval_status": "pending",
            "approval_reason": None,
            "created_tickets": [],
            "creation_errors": [],
            "standup_messages": [],
            "blockers": [],
            "review_summary": None,
        }
    )

    return result.get(
        "review_summary"
    )