"""Scrum Master Planner — version complète, 3 capacités LLM.

Toutes les classes suivent le même pattern que MeetingAnalyzer/
ChatSynthesizer du binôme : Protocol + Fake (tests) + LLM (réel).

Le RAG ne crée PAS de nouveau client Qdrant : il réutilise l'interface
KnowledgeSearch déjà construite par Omar (HttpKnowledgeSearch →
knowledge-service). Même logique pour le planning de sprint et pour
le sprint review summary.
"""
from typing import Protocol

from app.agents.knowledge_search import KnowledgeSearch, RetrievedChunk
from app.agents.scrum_master.schema import (
    ScrumMasterExtraction,
    StandupAnalysis,
    SprintReviewSummary,
)


# ── 1. PLANNER DE SPRINT (avec RAG) ─────────────────────────

class ScrumMasterPlanner(Protocol):
    def plan(
        self, backlog: list[str], sprint_goal: str, capacity: int, org_id: str
    ) -> ScrumMasterExtraction: ...


class FakeScrumMasterPlanner:
    """Planner déterministe pour les tests"""

    def __init__(self, extraction: ScrumMasterExtraction | None = None):
        self._extraction = extraction or ScrumMasterExtraction(
            sprint_name="Sprint Test",
            summary="Plan de test",
            selected_tickets=[],
            estimated_points=0,
            risks=[],
        )
        self.calls: list[dict] = []

    def plan(
        self, backlog: list[str], sprint_goal: str, capacity: int, org_id: str
    ) -> ScrumMasterExtraction:
        self.calls.append(
            {"backlog": backlog, "goal": sprint_goal, "capacity": capacity, "org_id": org_id}
        )
        return self._extraction.model_copy(deep=True)


class LLMScrumMasterPlanner:
    """Génère le plan de sprint via LLM, enrichi par le RAG (historique sprints)."""

    _SYSTEM = (
        "You are an expert Scrum Master. Given a Jira backlog and sprint goal, "
        "select the best tickets for the sprint using the RICE framework "
        "(Reach, Impact, Confidence, Effort). "
        "Respect the team capacity in story points. "
        "Use the historical context from past sprints to calibrate your "
        "estimates and flag realistic risks — if past sprints with similar "
        "goals were delayed, say so explicitly in the risks list. "
        "Identify risks and generate a clear sprint summary."
    )

    def __init__(
        self,
        knowledge_search: KnowledgeSearch,
        temperature: float = 0.3,
        rag_top_k: int = 5,
        rag_collection: str = "sprints",
    ):
        self._knowledge_search = knowledge_search
        self._temperature = temperature
        self._rag_top_k = rag_top_k
        self._rag_collection = rag_collection

    def _model(self):
        from app.llm.provider import get_chat_model
        return get_chat_model(temperature=self._temperature)

    def _fetch_historical_context(self, org_id: str, sprint_goal: str) -> list[str]:
        """RAG : recherche les sprints passés avec un objectif similaire."""
        try:
            chunks: list[RetrievedChunk] = self._knowledge_search.search(
                org_id=org_id,
                collection=self._rag_collection,
                query=sprint_goal,
                top_k=self._rag_top_k,
            )
        except Exception as e:
            print(f"⚠️ RAG indisponible pour le Scrum Master, on continue sans contexte: {e}")
            return []
        return [c.text for c in chunks if c.text.strip()]

    def plan(
        self, backlog: list[str], sprint_goal: str, capacity: int, org_id: str
    ) -> ScrumMasterExtraction:
        historical_context = self._fetch_historical_context(org_id, sprint_goal)

        model = self._model().with_structured_output(ScrumMasterExtraction)

        context_block = (
            "Historique des sprints similaires (RAG — utilise ça pour calibrer "
            "tes estimations et identifier des risques réalistes):\n"
            + "\n".join(f"- {c}" for c in historical_context)
            if historical_context
            else "Aucun historique de sprint similaire trouvé."
        )

        prompt = (
            f"{self._SYSTEM}\n\n"
            f"Sprint Goal: {sprint_goal}\n"
            f"Team Capacity: {capacity} story points\n"
            f"Backlog tickets:\n" + "\n".join(f"- {t}" for t in backlog) + "\n\n"
            f"{context_block}"
        )
        return model.invoke(prompt)


# ── 2. ANALYSEUR DE STANDUP ─────────────────────────────────

class StandupAnalyzer(Protocol):
    def analyze(self, messages: list[str]) -> StandupAnalysis: ...


class FakeStandupAnalyzer:
    """Analyzer déterministe pour les tests"""

    def __init__(self, analysis: StandupAnalysis | None = None):
        self._analysis = analysis or StandupAnalysis()
        self.calls: list[list[str]] = []

    def analyze(self, messages: list[str]) -> StandupAnalysis:
        self.calls.append(messages)
        return self._analysis.model_copy(deep=True)


class LLMStandupAnalyzer:
    """Analyse les messages de standup Slack et détecte les blockers."""

    _SYSTEM = (
        "You are an assistant analyzing daily standup messages from a Slack "
        "channel. Extract accomplishments, blockers (with owner if mentioned), "
        "and concrete next actions."
    )

    def __init__(self, temperature: float = 0.2):
        self._temperature = temperature

    def _model(self):
        from app.llm.provider import get_chat_model
        return get_chat_model(temperature=self._temperature)

    def analyze(self, messages: list[str]) -> StandupAnalysis:
        model = self._model().with_structured_output(StandupAnalysis)
        prompt = (
            f"{self._SYSTEM}\n\n"
            f"Messages du standup:\n" + "\n".join(f"- {m}" for m in messages)
        )
        try:
            return model.invoke(prompt)
        except Exception as e:
            print(f"❌ Erreur analyse standup: {e}")
            return StandupAnalysis()


# ── 3. GÉNÉRATEUR DE SPRINT REVIEW SUMMARY ──────────────────

class ReviewSummaryGenerator(Protocol):
    def generate(
        self,
        sprint_id: str,
        sprint_name: str,
        goal: str,
        planned_points: int,
        completed_points: int,
        tickets_summary: list[dict],
        historical_context: list[str],
    ) -> SprintReviewSummary: ...


class FakeReviewSummaryGenerator:
    """Générateur déterministe pour les tests"""

    def __init__(self, summary: SprintReviewSummary | None = None):
        self._summary = summary
        self.calls: list[dict] = []

    def generate(self, sprint_id, sprint_name, goal, planned_points,
                 completed_points, tickets_summary, historical_context) -> SprintReviewSummary:
        self.calls.append({"sprint_id": sprint_id, "sprint_name": sprint_name})
        if self._summary:
            return self._summary.model_copy(deep=True)
        rate = (completed_points / planned_points) if planned_points else 0.0
        return SprintReviewSummary(
            sprint_id=sprint_id, sprint_name=sprint_name,
            executive_summary="Résumé de test", completion_rate=rate,
        )


class LLMReviewSummaryGenerator:
    """Génère le sprint review summary via LLM — langage clair pour stakeholders.

    Réutilise aussi le RAG (KnowledgeSearch) : on peut comparer ce sprint
    aux sprints précédents pour donner une recommandation contextualisée.
    """

    _SYSTEM = (
        "You are a Scrum Master writing a sprint review summary for "
        "non-technical stakeholders (executives, product owners). "
        "Use clear, business-friendly language — avoid engineering jargon. "
        "Be honest about what went wrong, but constructive. "
        "End with one concrete recommendation for the next sprint."
    )

    def __init__(self, knowledge_search: KnowledgeSearch | None = None, temperature: float = 0.3):
        self._knowledge_search = knowledge_search
        self._temperature = temperature

    def _model(self):
        from app.llm.provider import get_chat_model
        return get_chat_model(temperature=self._temperature)

    def generate(
        self,
        sprint_id: str,
        sprint_name: str,
        goal: str,
        planned_points: int,
        completed_points: int,
        tickets_summary: list[dict],
        historical_context: list[str],
    ) -> SprintReviewSummary:
        model = self._model().with_structured_output(SprintReviewSummary)

        tickets_block = "\n".join(
            f"- {t.get('title')} ({t.get('status')}, {t.get('points', 0)} pts)"
            for t in tickets_summary
        ) or "Aucun ticket détaillé fourni."

        context_block = (
            "Sprints précédents pour comparaison:\n" + "\n".join(f"- {c}" for c in historical_context)
            if historical_context
            else "Aucun sprint précédent disponible pour comparaison."
        )

        prompt = (
            f"{self._SYSTEM}\n\n"
            f"Sprint: {sprint_name} (id: {sprint_id})\n"
            f"Goal: {goal}\n"
            f"Points planifiés: {planned_points} — Points complétés: {completed_points}\n\n"
            f"Tickets du sprint:\n{tickets_block}\n\n"
            f"{context_block}"
        )

        try:
            summary = model.invoke(prompt)
            summary.sprint_id = sprint_id
            summary.sprint_name = sprint_name
            if planned_points:
                summary.completion_rate = completed_points / planned_points
            return summary
        except Exception as e:
            print(f"❌ Erreur génération sprint review summary: {e}")
            rate = (completed_points / planned_points) if planned_points else 0.0
            return SprintReviewSummary(
                sprint_id=sprint_id,
                sprint_name=sprint_name,
                executive_summary="Résumé indisponible — erreur de génération.",
                completion_rate=rate,
            )