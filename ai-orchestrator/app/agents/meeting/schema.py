from pydantic import BaseModel, Field


class ActionItem(BaseModel):
    task: str
    owner: str | None = None
    context: str = ""


class MeetingExtraction(BaseModel):
    """What the analyzer pulls out of a transcript (the LLM's structured output)."""

    summary: str = ""
    action_items: list[ActionItem] = Field(default_factory=list)
    decisions: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    topics: list[str] = Field(default_factory=list)


class MeetingProposal(BaseModel):
    org_id: str
    source: str  # "transcript" | "audio:<filename>"
    transcript_chars: int
    summary: str = ""
    action_items: list[ActionItem] = Field(default_factory=list)
    decisions: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    topics: list[str] = Field(default_factory=list)
