"""LangGraph pour le Scrum Master Agent — version complète, 5 fonctionnalités.

Trois graphes compilés séparément (entrées différentes), state partagé :

  Graphe 1 — Planification :
    START → fetch_backlog → plan_sprint → check_approval
              → [si gros volume] human_review → create_tickets → END
              → [sinon] create_tickets → END

  Graphe 2 — Standup :
    START → analyze_standup → create_blocker_tickets → END

  Graphe 3 — Sprint Review :
    START → fetch_sprint_history → generate_review_summary → END
"""

from typing import List, Dict, Any, Optional
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
import httpx
import os
import json
from datetime import datetime, timedelta

from app.agents.scrum_master.schema import (
    ScrumMasterState,
    SprintPlan,
    ApprovalStatus,
    BULK_WRITE_THRESHOLD,
)
from app.agents.scrum_master.planner import (
    ScrumMasterPlanner,
    StandupAnalyzer,
    ReviewSummaryGenerator,
)
from app.agents.knowledge_search import KnowledgeSearch
from app.llm.provider import get_chat_model

MCP_GATEWAY_BASE_URL = os.getenv("MCP_GATEWAY_BASE_URL", "http://host.docker.internal:8001/api/v1/mcp/jira")


# ═══════════════════════════════════════════════════════════
# CRÉATION DE SPRINT DANS ORIGIN DB
# ═══════════════════════════════════════════════════════════

def create_jira_sprint(org_id: str, sprint_name: str, sprint_goal: str, board_id: str = "10000"):
    """
    Crée le sprint dans PostgreSQL (Origin DB).
    Jira free plan ne supporte pas la création de sprint via API.
    """
    try:
        start_date = datetime.now().strftime("%Y-%m-%d")
        end_date = (datetime.now() + timedelta(days=14)).strftime("%Y-%m-%d")

        # Créer le sprint dans Origin DB
        origin_resp = httpx.post(
            "http://origin-sprint-service-1:8001/api/v1/sprints",
            json={
                "org_id": org_id,
                "name": sprint_name,
                "goal": sprint_goal,
                "planned_points": 40,
                "start_date": start_date,
                "end_date": end_date,
                "status": "active",
            },
            timeout=30.0,
        )

        if origin_resp.status_code in (200, 201):
            sprint = origin_resp.json()
            print(f"✅ Sprint créé en DB: {sprint.get('id')} - {sprint_name}")
            return sprint
        else:
            print(f"⚠️ Erreur création sprint DB: {origin_resp.status_code} - {origin_resp.text}")
            return None

    except Exception as e:
        print(f"❌ Erreur création sprint: {e}")
        return None


def link_ticket_to_sprint(sprint_id: str, ticket_key: str):
    """
    Appelle le sprint-service pour lier un ticket Jira au sprint Origin.
    """
    try:
        resp = httpx.post(
            "http://origin-sprint-service-1:8001/api/v1/sprint_tickets/",
            json={
                "sprint_id": sprint_id,
                "ticket_key": ticket_key
            },
            timeout=10.0
        )
        if resp.status_code in (200, 201):
            print(f"✅ Ticket {ticket_key} lié au sprint {sprint_id}")
        else:
            print(f"⚠️ Erreur lien ticket→sprint: {resp.status_code} - {resp.text}")
    except Exception as e:
        print(f"⚠️ Erreur lors de l'appel de lien: {e}")


# ═══════════════════════════════════════════════════════════
# GRAPHE 1 — PLANIFICATION DE SPRINT (+ human-in-the-loop)
# ═══════════════════════════════════════════════════════════

def build_scrum_master_agent(planner: ScrumMasterPlanner) -> CompiledStateGraph:
    """Flow: START → fetch_backlog → plan_sprint → check_approval
                → [human_review si besoin] → create_tickets → END
    """

    def fetch_backlog(state: ScrumMasterState) -> Dict[str, Any]:
        """Fetch le vrai backlog Jira si backlog vide."""
        backlog = state.get("backlog") or []

        if not backlog:
            try:
                resp = httpx.get(f"{MCP_GATEWAY_BASE_URL}/get_board", timeout=15.0)
                if resp.status_code == 200:
                    data = resp.json()
                    issues = []
                    for project in data.get("projects", []):
                        for issue in project.get("issues", []):
                            summary = issue.get("fields", {}).get("summary", "")
                            key = issue.get("key", "")
                            if summary:
                                issues.append(f"{key}: {summary}")
                    backlog = issues[:20]
                    print(f"✅ Backlog Jira chargé: {len(backlog)} tickets")
                else:
                    print(f"⚠️ get_board a répondu {resp.status_code}")
            except Exception as e:
                print(f"⚠️ Impossible de charger le backlog Jira: {e}")

        return {"backlog": backlog}

    def plan_sprint(state: ScrumMasterState) -> Dict[str, Any]:
        """LLM + RAG (via planner) pour planifier le sprint."""
        backlog = state["backlog"]
        goal = state["sprint_goal"]
        capacity = state.get("capacity", 40)
        org_id = state["org_id"]

        extraction = planner.plan(backlog, goal, capacity, org_id)

        sprint_plan = SprintPlan(
            org_id=org_id,
            sprint_name=extraction.sprint_name,
            goal=goal,
            tickets=extraction.selected_tickets,
            ticket_details=extraction.ticket_details,
            estimated_points=extraction.estimated_points,
            risks=extraction.risks,
            summary=extraction.summary,
        )

        return {"sprint_plan": sprint_plan, "extraction": extraction}

    def check_approval(state: ScrumMasterState) -> Dict[str, Any]:
        """Human-in-the-loop : décide si une revue humaine est nécessaire."""
        sprint_plan = state.get("sprint_plan")
        n_tickets = len(sprint_plan.ticket_details) if sprint_plan else 0

        if n_tickets > BULK_WRITE_THRESHOLD:
            return {
                "requires_approval": True,
                "approval_reason": (
                    f"{n_tickets} tickets à créer (> seuil de {BULK_WRITE_THRESHOLD}) "
                    f"— revue humaine requise avant écriture."
                ),
                "approval_status": ApprovalStatus.PENDING_APPROVAL,
            }

        return {
            "requires_approval": False,
            "approval_reason": None,
            "approval_status": ApprovalStatus.AUTO_APPROVED,
        }

    def route_after_approval(state: ScrumMasterState) -> str:
        """Routing conditionnel."""
        if state.get("approval_status") == ApprovalStatus.PENDING_APPROVAL:
            return "end_pending"
        return "create_tickets"

    def create_tickets(state: ScrumMasterState) -> Dict[str, Any]:
        """Crée le sprint ET les tickets dans Jira."""
        sprint_plan = state.get("sprint_plan")
        if not sprint_plan:
            return {"created_tickets": [], "creation_errors": ["Aucun plan"]}

        created_tickets, errors = [], []
        sprint = None

        # 1. Créer le sprint dans Origin DB
        sprint = create_jira_sprint(
            org_id=state["org_id"],
            sprint_name=sprint_plan.sprint_name or f"Sprint: {sprint_plan.goal}",
            sprint_goal=sprint_plan.goal,
            board_id="10000"
        )

        if not sprint:
            errors.append("Impossible de créer le sprint dans Jira")

        # 2. Créer les tickets dans Jira
        for detail in sprint_plan.ticket_details:
            try:
                ticket_data = {
                    "project_key": "KAN",
                    "title": detail.title,
                    "description": detail.description or "",
                    "ticket_type": detail.type or "Task",
                    "priority": "Medium",
                }

                # Ajouter le sprint_id au ticket si disponible
                if sprint and sprint.get("id"):
                    ticket_data["sprint_id"] = sprint["id"]

                resp = httpx.post(
                    f"{MCP_GATEWAY_BASE_URL}/create_ticket",
                    json=ticket_data,
                    timeout=30.0,
                )
                if resp.status_code == 200:
                    data = resp.json()
                    if data.get("key"):
                        created_tickets.append(data)
                        print(f"✅ Ticket créé: {data['key']}")
                        # ✅ Lier le ticket au sprint dans la table sprint_tickets
                        if sprint and sprint.get("id"):
                            link_ticket_to_sprint(sprint["id"], data["key"])
                else:
                    errors.append(f"Erreur {resp.status_code} pour {detail.title}")
            except Exception as e:
                errors.append(f"Exception: {str(e)}")

        return {
            "created_tickets": created_tickets,
            "creation_errors": errors,
            "sprint_created": sprint,
        }

    # Construction du graphe
    graph = StateGraph(ScrumMasterState)
    graph.add_node("fetch_backlog", fetch_backlog)
    graph.add_node("plan_sprint", plan_sprint)
    graph.add_node("check_approval", check_approval)
    graph.add_node("create_tickets", create_tickets)

    graph.add_edge(START, "fetch_backlog")
    graph.add_edge("fetch_backlog", "plan_sprint")
    graph.add_edge("plan_sprint", "check_approval")
    graph.add_conditional_edges(
        "check_approval",
        route_after_approval,
        {"create_tickets": "create_tickets", "end_pending": END},
    )
    graph.add_edge("create_tickets", END)

    return graph.compile()


def run_scrum_master_agent(
    planner: ScrumMasterPlanner,
    org_id: str,
    backlog: list[str],
    sprint_goal: str,
    capacity: int = 40,
) -> Dict[str, Any]:
    """Retourne un dict avec le plan ET le statut d'approbation."""
    agent = build_scrum_master_agent(planner)
    final = agent.invoke({
        "org_id": org_id,
        "backlog": backlog,
        "sprint_goal": sprint_goal,
        "capacity": capacity,
        "sprint_plan": None,
        "extraction": None,
    })
    return {
        "sprint_plan": final["sprint_plan"],
        "approval_status": final.get("approval_status", ApprovalStatus.AUTO_APPROVED),
        "approval_reason": final.get("approval_reason"),
        "created_tickets": final.get("created_tickets", []),
        "creation_errors": final.get("creation_errors", []),
        "sprint_created": final.get("sprint_created"),
    }


def resume_after_approval(
    planner: ScrumMasterPlanner,
    org_id: str,
    sprint_plan: SprintPlan,
    approved: bool,
) -> Dict[str, Any]:
    """Reprend le flow après une décision humaine explicite."""
    if not approved:
        return {
            "approval_status": ApprovalStatus.REJECTED,
            "created_tickets": [],
            "creation_errors": [],
        }

    agent = build_scrum_master_agent(planner)
    final = agent.invoke({
        "org_id": org_id,
        "backlog": [],
        "sprint_goal": sprint_plan.goal,
        "capacity": 0,
        "sprint_plan": sprint_plan,
        "extraction": None,
        "approval_status": ApprovalStatus.APPROVED,
        "requires_approval": False,
    })
    return {
        "approval_status": ApprovalStatus.APPROVED,
        "created_tickets": final.get("created_tickets", []),
        "creation_errors": final.get("creation_errors", []),
        "sprint_created": final.get("sprint_created"),
    }


# ═══════════════════════════════════════════════════════════
# GRAPHE 2 — ANALYSE STANDUP
# ═══════════════════════════════════════════════════════════

def build_standup_agent(analyzer: StandupAnalyzer) -> CompiledStateGraph:
    """Flow: START → analyze_standup → create_blocker_tickets → END"""

    def analyze_standup_node(state: ScrumMasterState) -> Dict[str, Any]:
        messages = state.get("standup_messages") or []
        analysis = analyzer.analyze(messages)
        return {"standup_analysis": analysis}

    def create_blocker_tickets(state: ScrumMasterState) -> Dict[str, Any]:
        analysis = state.get("standup_analysis")
        if not analysis or not analysis.blockers:
            return {"blockers_created": []}

        created = []
        for blocker in analysis.blockers:
            try:
                resp = httpx.post(
                    f"{MCP_GATEWAY_BASE_URL}/create_ticket",
                    json={
                        "project_key": "KAN",
                        "title": f"Blocker: {blocker.title}",
                        "description": (
                            f"{blocker.description}\n\nOwner signalé: {blocker.owner}"
                            if blocker.owner else blocker.description
                        ),
                        "ticket_type": "Bug",
                        "priority": "High",
                    },
                    timeout=30.0,
                )
                if resp.status_code == 200:
                    data = resp.json()
                    created.append(data)
                    print(f"✅ Ticket blocker créé: {data.get('key')}")
            except Exception as e:
                print(f"❌ Erreur création blocker: {e}")

        return {"blockers_created": created}

    graph = StateGraph(ScrumMasterState)
    graph.add_node("analyze_standup", analyze_standup_node)
    graph.add_node("create_blocker_tickets", create_blocker_tickets)
    graph.add_edge(START, "analyze_standup")
    graph.add_edge("analyze_standup", "create_blocker_tickets")
    graph.add_edge("create_blocker_tickets", END)

    return graph.compile()


async def analyze_standup(messages: List[str]) -> Dict[str, Any]:
    """Analyse les messages du standup et crée des tickets blocker"""
    llm = get_chat_model()
    
    prompt = f"""
    Tu es un Scrum Master expert. Analyse ces messages de standup en français.
    
    Messages:
    {chr(10).join(f'- {msg}' for msg in messages)}
    
    Instructions:
    1. Accomplissements = ce qui a été terminé (mots-clés: "fini", "terminé")
    2. Blockers = problèmes qui empêchent d'avancer (mots-clés: "bloqué", "attends", "problème")
    3. Actions = ce qui doit être fait (mots-clés: "vais commencer", "dois faire")
    
    Retourne UNIQUEMENT du JSON valide, sans texte avant ou après:
    {{
        "accomplishments": ["accomplissement 1", "accomplissement 2"],
        "blockers": [{{"title": "titre du blocker", "description": "description", "owner": ""}}],
        "actions": ["action 1", "action 2"]
    }}
    
    Si aucun blocker n'est détecté, retourne une liste vide pour blockers: []
    """
    
    try:
        response = llm.invoke(prompt)
        content = response.content if hasattr(response, 'content') else str(response)
        
        print(f"📝 Contenu brut LLM: {content[:200]}...")
        
        # Nettoyer le contenu
        content = content.strip()
        if content.startswith('```json'):
            content = content[7:]
        if content.startswith('```'):
            content = content[3:]
        if content.endswith('```'):
            content = content[:-3]
        content = content.strip()
        
        if not content:
            print("⚠️ Contenu vide, utilisation des valeurs par défaut")
            analysis = {
                "accomplishments": ["Tâches terminées"],
                "blockers": [],
                "actions": ["Continuer le travail"]
            }
        else:
            analysis = json.loads(content)
            
        print(f"✅ Analyse LLM: {analysis}")
        
        # ── CRÉATION DES TICKETS BLOCKER DANS JIRA ──
        blockers = analysis.get("blockers", [])
        created_count = 0
        
        for blocker in blockers:
            try:
                print(f"📝 Création ticket blocker: {blocker.get('title')}")
                
                response = httpx.post(
                    f"{MCP_GATEWAY_BASE_URL}/create_ticket",
                    json={
                        "project_key": "KAN",
                        "title": f"Blocker: {blocker.get('title', 'Sans titre')}",
                        "description": blocker.get("description", ""),
                        "ticket_type": "Task",
                        "priority": "High",
                    },
                    timeout=30.0
                )
                print(f"📡 Status: {response.status_code}")
                
                if response.status_code == 200:
                    ticket_data = response.json()
                    print(f"📝 Réponse complète de Jira: {ticket_data}")
                    print(f"✅ Ticket blocker créé: {ticket_data.get('key', 'CLÉ NON TROUVÉE')}")
                    created_count += 1
                else:
                    print(f"❌ Erreur {response.status_code}: {response.text}")
            except Exception as e:
                print(f"❌ Erreur création blocker: {e}")
        
        analysis["blockers_created"] = created_count
        
    except json.JSONDecodeError as e:
        print(f"❌ Erreur JSON: {e}")
        print(f"📝 Contenu reçu: {content if 'content' in locals() else 'aucun'}")
        analysis = {
            "accomplishments": ["Analyse en cours"],
            "blockers": [],
            "actions": [],
            "blockers_created": 0
        }
    except Exception as e:
        print(f"❌ Erreur analyse standup: {e}")
        analysis = {
            "accomplishments": [],
            "blockers": [],
            "actions": [],
            "blockers_created": 0
        }
    
    return {
        "status": "success",
        "analysis": analysis,
        "blockers_created": analysis.get("blockers_created", 0)
    }


def run_standup_analysis(
    analyzer,
    org_id: str,
    messages: List[str],
) -> Dict[str, Any]:
    """Exécute l'analyse standup complète."""
    import asyncio
    result = asyncio.run(analyze_standup(messages))
    return result


# ═══════════════════════════════════════════════════════════
# GRAPHE 3 — SPRINT REVIEW SUMMARY
# ═══════════════════════════════════════════════════════════

def build_review_summary_agent(
    generator: ReviewSummaryGenerator,
    knowledge_search: KnowledgeSearch | None = None,
    rag_collection: str = "sprints",
) -> CompiledStateGraph:
    """Flow: START → fetch_sprint_history → generate_review_summary → END"""

    def fetch_sprint_history(state: ScrumMasterState) -> Dict[str, Any]:
        """RAG : récupère des sprints passés pour contextualiser le résumé."""
        if not knowledge_search:
            return {"historical_context": []}

        try:
            chunks = knowledge_search.search(
                org_id=state["org_id"],
                collection=rag_collection,
                query=state.get("sprint_name", "") or state.get("sprint_id", ""),
                top_k=3,
            )
            return {"historical_context": [c.text for c in chunks if c.text.strip()]}
        except Exception as e:
            print(f"⚠️ RAG indisponible pour le review summary: {e}")
            return {"historical_context": []}

    def generate_review_summary_node(state: ScrumMasterState) -> Dict[str, Any]:
        summary = generator.generate(
            sprint_id=state["sprint_id"],
            sprint_name=state.get("sprint_name", ""),
            goal=state.get("sprint_goal", ""),
            planned_points=state.get("planned_points", 0),
            completed_points=state.get("completed_points", 0),
            tickets_summary=state.get("sprint_tickets_summary", []),
            historical_context=state.get("historical_context", []),
        )
        return {"review_summary": summary}

    graph = StateGraph(ScrumMasterState)
    graph.add_node("fetch_sprint_history", fetch_sprint_history)
    graph.add_node("generate_review_summary", generate_review_summary_node)
    graph.add_edge(START, "fetch_sprint_history")
    graph.add_edge("fetch_sprint_history", "generate_review_summary")
    graph.add_edge("generate_review_summary", END)

    return graph.compile()


def run_review_summary(
    generator: ReviewSummaryGenerator,
    org_id: str,
    sprint_id: str,
    sprint_name: str,
    sprint_goal: str,
    planned_points: int,
    completed_points: int,
    sprint_tickets_summary: list[dict],
    knowledge_search: KnowledgeSearch | None = None,
):
    agent = build_review_summary_agent(generator, knowledge_search)
    final = agent.invoke({
        "org_id": org_id,
        "sprint_id": sprint_id,
        "sprint_name": sprint_name,
        "sprint_goal": sprint_goal,
        "planned_points": planned_points,
        "completed_points": completed_points,
        "sprint_tickets_summary": sprint_tickets_summary,
        "historical_context": [],
        "review_summary": None,
    })
    return final["review_summary"]