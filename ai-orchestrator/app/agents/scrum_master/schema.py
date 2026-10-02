"""Modèles de données pour le Scrum Master Agent — version complète.

Couvre les 5 fonctionnalités de la spec :
1. Plan de sprint depuis backlog Jira
2. Analyse standup Slack + détection blockers
3. RAG historique des sprints (Qdrant via KnowledgeSearch)
4. Création tickets blocker dans Jira (MCP)
5. Sprint review summaries pour stakeholders
"""
from typing import TypedDict

from pydantic import BaseModel, Field

# ── PLANIFICATION DE SPRINT ─────────────────────────────────

class TicketPlan(BaseModel):
    """Un ticket généré par l'agent"""
    title: str
    description: str = ""
    priority: str = "medium"  # high | medium | low
    points: int = 3
    type: str = "Task"  # Task | Story | Bug


class SprintPlan(BaseModel):
    """Plan de sprint généré par l'agent"""
    org_id: str
    sprint_name: str
    goal: str
    tickets: list[str]
    ticket_details: list[TicketPlan] = Field(default_factory=list)
    estimated_points: int
    risks: list[str] = Field(default_factory=list)
    summary: str = ""


class ScrumMasterExtraction(BaseModel):
    """Structured output from Claude for sprint planning"""
    sprint_name: str
    summary: str = ""
    selected_tickets: list[str] = Field(default_factory=list)
    ticket_details: list[TicketPlan] = Field(default_factory=list)
    estimated_points: int = 0
    risks: list[str] = Field(default_factory=list)
    reasoning: str = ""


# ── STANDUP ──────────────────────────────────────────────────

class BlockerItem(BaseModel):
    """Un blocker détecté dans les messages de standup"""
    title: str
    description: str = ""
    owner: str = ""


class StandupAnalysis(BaseModel):
    """Structured output from Claude pour l'analyse du standup quotidien"""
    accomplishments: list[str] = Field(default_factory=list)
    blockers: list[BlockerItem] = Field(default_factory=list)
    actions: list[str] = Field(default_factory=list)
    summary: str = ""


# ── SPRINT REVIEW SUMMARY ───────────────────────────────────

class SprintReviewSummary(BaseModel):
    """Résumé de fin de sprint, généré pour les stakeholders"""
    sprint_id: str
    sprint_name: str = ""
    executive_summary: str = ""        # 2-3 phrases, langage non-technique
    completion_rate: float = 0.0       # completed_points / planned_points
    highlights: list[str] = Field(default_factory=list)   # ce qui a bien marché
    concerns: list[str] = Field(default_factory=list)      # ce qui a posé problème
    carry_over: list[str] = Field(default_factory=list)    # tickets non terminés
    recommendation: str = ""            # conseil pour le prochain sprint


# ── HUMAN-IN-THE-LOOP ────────────────────────────────────────

class ApprovalStatus:
    AUTO_APPROVED = "auto_approved"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    REJECTED = "rejected"


# Seuils déclenchant une revue humaine avant écriture massive dans Jira
# (cohérent avec le blueprint global : >20 tickets ou changement de scope)
BULK_WRITE_THRESHOLD = 20


# ── ÉTAT DU GRAPHE LANGGRAPH ────────────────────────────────

class ScrumMasterState(TypedDict, total=False):
    """État partagé par tous les graphes du Scrum Master Agent.

    total=False : chaque champ est optionnel, chaque node ne remplit
    que ce qu'il calcule réellement. Les 3 graphes (planification,
    standup, review) utilisent ce même state mais n'en lisent/écrivent
    que la portion qui les concerne.
    """
    org_id: str

    # --- Planification ---
    backlog: list[str]
    sprint_goal: str
    capacity: int
    sprint_plan: SprintPlan | None
    extraction: ScrumMasterExtraction | None
    historical_context: list[str]  # RAG — sprints similaires passés

    # --- Human-in-the-loop ---
    requires_approval: bool
    approval_reason: str | None
    approval_status: str  # voir ApprovalStatus

    # --- Création de tickets ---
    created_tickets: list[dict]
    creation_errors: list[str]

    # --- Standup ---
    standup_messages: list[str]
    standup_analysis: StandupAnalysis | None
    blockers_created: list[dict]

    # --- Sprint review summary ---
    sprint_id: str
    sprint_name: str
    planned_points: int
    completed_points: int
    sprint_tickets_summary: list[dict]  # [{"title":..., "status":..., "points":...}, ...]
    review_summary: SprintReviewSummary | None