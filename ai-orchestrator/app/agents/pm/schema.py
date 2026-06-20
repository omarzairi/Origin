from pydantic import BaseModel, Field


class Requirement(BaseModel):
    id: str
    text: str
    kind: str = "functional"  # functional | non_functional


class Story(BaseModel):
    title: str
    description: str = ""
    acceptance_criteria: list[str] = Field(default_factory=list)
    subtasks: list[str] = Field(default_factory=list)


class Epic(BaseModel):
    title: str
    description: str = ""
    priority: str | None = None  # set by a future prioritization node
    stories: list[Story] = Field(default_factory=list)


class BacklogProposal(BaseModel):
    org_id: str
    source: str  # "text" | "file:<file_id>"
    requirement_count: int
    epics: list[Epic] = Field(default_factory=list)


# Wrappers so the LLM can return a single structured object per step.
class RequirementList(BaseModel):
    requirements: list[Requirement] = Field(default_factory=list)


class EpicList(BaseModel):
    epics: list[Epic] = Field(default_factory=list)
