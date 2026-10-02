from __future__ import annotations

import json
import os
from typing import Protocol

import httpx

from app.agents.scrum_master.schema import (
    BlockerItem,
    SprintPlan,
    SprintReviewSummary,
    StandupAnalysis,
    TicketPlan,
)

MCP_URL = os.getenv("MCP_GATEWAY_BASE_URL", "http://sprint-service:8001/api/v1/mcp/jira")
PROJECT_KEY = os.getenv("JIRA_PROJECT_KEY", "SCRUM")


class ScrumMasterPlanner(Protocol):
    def plan(self, org_id: str, backlog: list[str], sprint_goal: str) -> SprintPlan: ...


class StandupAnalyzerProtocol(Protocol):
    def analyze(self, messages: list[str]) -> StandupAnalysis: ...


class ReviewSummaryGeneratorProtocol(Protocol):
    def generate(self, **kwargs) -> SprintReviewSummary: ...


def _parse_json(text: str) -> dict:
    text = text.strip()
    if "```" in text:
        parts = text.split("```")
        for part in parts:
            part = part.strip()
            if part.startswith("json"):
                text = part[4:].strip()
                break
            elif part.startswith("{") or part.startswith("["):
                text = part.strip()
                break
    return json.loads(text.strip())


class LLMScrumMasterPlanner:

    _PLAN_PROMPT = (
        "You are an expert Scrum Master. Given a sprint goal and backlog, create a sprint plan. "
        "Use RICE analysis to select and prioritize tickets. "
        "Return ONLY a JSON object like: "
        '{"sprint_name": "Sprint X - ...", "summary": "...", "selected_tickets": ["..."], '
        '"ticket_details": [{"title": "...", "description": "...", "type": "Task", '
        '"priority": "high", "points": 5}], '
        '"estimated_points": 30, "risks": ["..."], "reasoning": "..."} '
        "No markdown, no explanation, just JSON."
    )

    def __init__(self, knowledge_search=None, temperature: float = 0.2):
        self._temperature = temperature
        self.knowledge_search = knowledge_search
        self.mcp_url = MCP_URL
        self.project_key = PROJECT_KEY

    def _model(self):
        from app.llm.provider import get_chat_model
        return get_chat_model(temperature=self._temperature)

    def plan(self, org_id: str, backlog: list[str], sprint_goal: str) -> SprintPlan:
        model = self._model()
        backlog_text = "\n".join(f"- {t}" for t in backlog)
        prompt = f"{self._PLAN_PROMPT}\n\nSprint Goal: {sprint_goal}\n\nBacklog:\n{backlog_text}"
        result = model.invoke(prompt)
        data = _parse_json(result.content)

        ticket_details = [
            TicketPlan(
                title=t.get("title", ""),
                description=t.get("description", ""),
                type=t.get("type", "Task"),
                priority=t.get("priority", "medium"),
                points=t.get("points", 3),
            )
            for t in data.get("ticket_details", [])
        ]

        return SprintPlan(
            org_id=org_id,
            sprint_name=data.get("sprint_name", f"Sprint - {sprint_goal}"),
            goal=sprint_goal,
            tickets=data.get("selected_tickets", backlog),
            ticket_details=ticket_details,
            estimated_points=data.get("estimated_points", sum(t.points for t in ticket_details)),
            risks=data.get("risks", []),
            summary=data.get("summary", ""),
        )

    def create_ticket_in_jira(
        self,
        title: str,
        description: str = "",
        ticket_type: str = "Task",
        priority: str = "medium",
        points: int = 0,
    ) -> dict:
        try:
            resp = httpx.post(
                f"{self.mcp_url}/create_ticket",
                json={
                    "project_key": self.project_key,
                    "title": title,
                    "description": description,
                    "ticket_type": ticket_type,
                    "story_points": points,
                },
                timeout=15.0,
            )
            if resp.status_code == 200:
                return resp.json()
            return {"error": f"Erreur {resp.status_code}: {resp.text}"}
        except Exception as e:
            return {"error": str(e)}


class LLMStandupAnalyzer:

    _PROMPT = (
        "You are a Scrum Master analyzing daily standup messages. "
        "Identify blockers, accomplishments, and actions needed. "
        "Return ONLY a JSON object like: "
        '{"accomplishments": ["..."], '
        '"blockers": [{"title": "...", "description": "...", "owner": ""}], '
        '"actions": ["..."]} '
        "No markdown, no explanation, just JSON."
    )

    def __init__(self, temperature: float = 0.1):
        self._temperature = temperature

    def _model(self):
        from app.llm.provider import get_chat_model
        return get_chat_model(temperature=self._temperature)

    def analyze(self, messages: list[str]) -> StandupAnalysis:
        model = self._model()
        text_messages = "\n".join(f"- {m}" for m in messages)
        result = model.invoke(f"{self._PROMPT}\n\nStandup messages:\n{text_messages}")
        data = _parse_json(result.content)

        blockers = [
            BlockerItem(
                title=b.get("title", str(b)),
                description=b.get("description", ""),
                owner=b.get("owner", ""),
            )
            for b in data.get("blockers", [])
        ]

        return StandupAnalysis(
            accomplishments=data.get("accomplishments", []),
            blockers=blockers,
            actions=data.get("actions", []),
            summary=(
                f"accomplishments={data.get('accomplishments', [])} "
                f"blockers={blockers} "
                f"actions={data.get('actions', [])}"
            ),
        )


class LLMReviewSummaryGenerator:

    _PROMPT = (
    "You are a Scrum Master writing a sprint review summary for stakeholders. "
    "Be concise, executive-friendly, and highlight key achievements, concerns, "
    "unfinished work, and recommendations. "
    "Return ONLY a JSON object like: "
    '{"executive_summary": "...", '
    '"highlights": ["..."], '
    '"concerns": ["..."], '
    '"carry_over": ["..."], '
    '"recommendation": "..."} '
    "No markdown, no explanation, just JSON."
)

    def __init__(self, knowledge_search=None, temperature: float = 0.2):
        self._temperature = temperature
        self.knowledge_search = knowledge_search

    def _model(self):
        from app.llm.provider import get_chat_model
        return get_chat_model(temperature=self._temperature)

    def generate(
        self,
        org_id: str,
        sprint_id: str,
        sprint_name: str,
        sprint_goal: str,
        planned_points: int,
        completed_points: int,
        sprint_tickets_summary: list[dict],
        **kwargs,
    ) -> SprintReviewSummary:
        model = self._model()
        tickets_text = "\n".join(
            f"- {t.get('title', '')}: {t.get('status', '')}"
            for t in sprint_tickets_summary
        )
        prompt = (
            f"{self._PROMPT}\n\n"
            f"Sprint: {sprint_name}\n"
            f"Goal: {sprint_goal}\n"
            f"Planned points: {planned_points}\n"
            f"Completed points: {completed_points}\n"
            f"Tickets:\n{tickets_text}"
        )
        result = model.invoke(prompt)
        data = _parse_json(result.content)

        return SprintReviewSummary(
    sprint_id=sprint_id,
    sprint_name=sprint_name,
    executive_summary=data.get("executive_summary", ""),
    completion_rate=completed_points / max(planned_points, 1),
    highlights=data.get("achievements", []),
    concerns=data.get("risks_identified", []),
    carry_over=data.get("carry_over", []),
    recommendation=(
        data.get("recommendations", [""])[0]
        if data.get("recommendations")
        else ""
    ),
)