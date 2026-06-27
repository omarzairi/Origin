from typing import Protocol

from app.agents.meeting.schema import MeetingExtraction


class MeetingAnalyzer(Protocol):
    def analyze(self, transcript: str) -> MeetingExtraction: ...


class FakeMeetingAnalyzer:
    """Deterministic analyzer for tests — returns a canned extraction, records calls."""

    def __init__(self, extraction: MeetingExtraction | None = None):
        self._extraction = extraction or MeetingExtraction()
        self.calls: list[str] = []

    def analyze(self, transcript: str) -> MeetingExtraction:
        self.calls.append(transcript)
        return self._extraction.model_copy(deep=True)


class LLMMeetingAnalyzer:
    """Real analyzer: multi-provider chat model + structured output."""

    _ANALYZE = (
        "You are a meeting analyst. Read the transcript and extract: a short summary, "
        "action items (task, owner if named, brief context), key decisions, risks or "
        "blockers raised, and the main discussion topics."
    )

    def __init__(self, temperature: float = 0.2):
        self._temperature = temperature

    def _model(self):  # pragma: no cover - requires a configured provider
        from app.llm.provider import get_chat_model

        return get_chat_model(temperature=self._temperature)

    def analyze(self, transcript: str) -> MeetingExtraction:  # pragma: no cover
        model = self._model().with_structured_output(MeetingExtraction)
        return model.invoke(f"{self._ANALYZE}\n\nTranscript:\n{transcript}")
