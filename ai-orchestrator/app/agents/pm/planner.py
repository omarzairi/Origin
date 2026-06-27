from typing import Protocol

from app.agents.pm.schema import Epic, EpicList, Requirement, RequirementList


class Planner(Protocol):
    def extract_requirements(self, prd_text: str) -> list[Requirement]: ...

    def generate_epics(self, requirements: list[Requirement]) -> list[Epic]: ...


class FakePlanner:
    """Deterministic planner for tests — returns canned data, records calls."""

    def __init__(
        self,
        requirements: list[Requirement] | None = None,
        epics: list[Epic] | None = None,
    ):
        self._requirements = requirements or []
        self._epics = epics or []
        self.calls: list[tuple] = []

    def extract_requirements(self, prd_text: str) -> list[Requirement]:
        self.calls.append(("extract", prd_text))
        return list(self._requirements)

    def generate_epics(self, requirements: list[Requirement]) -> list[Epic]:
        self.calls.append(("generate", requirements))
        return list(self._epics)


class LLMPlanner:
    """Real planner: multi-provider chat model + structured output."""

    _EXTRACT = (
        "You are a product analyst. Extract the functional and non-functional "
        "requirements from the PRD below. Give each a short id like R1, R2."
    )
    _GENERATE = (
        "You are a product manager. Group these requirements into epics, each with "
        "user stories. Every story needs a title, description, acceptance criteria, "
        "and subtasks."
    )

    def __init__(self, temperature: float = 0.2):
        self._temperature = temperature

    def _model(self):  # pragma: no cover - requires a configured provider
        from app.llm.provider import get_chat_model

        return get_chat_model(temperature=self._temperature)

    def extract_requirements(self, prd_text: str) -> list[Requirement]:  # pragma: no cover
        model = self._model().with_structured_output(RequirementList)
        result = model.invoke(f"{self._EXTRACT}\n\nPRD:\n{prd_text}")
        return result.requirements

    def generate_epics(self, requirements: list[Requirement]) -> list[Epic]:  # pragma: no cover
        model = self._model().with_structured_output(EpicList)
        rendered = "\n".join(f"- [{r.kind}] {r.id}: {r.text}" for r in requirements)
        result = model.invoke(f"{self._GENERATE}\n\nRequirements:\n{rendered}")
        return result.epics
