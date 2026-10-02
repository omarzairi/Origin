from typing import TypedDict

from app.agents.scrum_master.schema import SprintPlan


class ScrumMasterState(TypedDict):

    org_id: str

    sprint_id: str

    backlog: list[str]

    sprint_goal: str

    sprint_plan: SprintPlan | None

    approval_status: str

    approval_reason: str | None

    created_tickets: list[str]

    creation_errors: list[str]

    standup_messages: list[str]

    blockers: list[dict]

    review_summary: str | None

    sprint_tickets_summary: list[dict]