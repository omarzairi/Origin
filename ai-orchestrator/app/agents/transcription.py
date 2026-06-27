import tempfile
from pathlib import Path
from typing import Protocol

from app.config import settings


class Transcriber(Protocol):
    def transcribe(self, audio: bytes, filename: str) -> str: ...


class FakeTranscriber:
    """Deterministic transcriber for tests — returns canned text, records calls."""

    def __init__(self, transcript: str = "fake transcript"):
        self._transcript = transcript
        self.calls: list[tuple[bytes, str]] = []

    def transcribe(self, audio: bytes, filename: str) -> str:
        self.calls.append((audio, filename))
        return self._transcript


class FasterWhisperTranscriber:
    """Real transcriber: local faster-whisper on CPU. No API key required."""

    def __init__(self, model_size: str = "base"):
        self._model_size = model_size
        self._model = None

    def _load(self):  # pragma: no cover - downloads/loads a model
        if self._model is None:
            from faster_whisper import WhisperModel

            self._model = WhisperModel(self._model_size, device="cpu", compute_type="int8")
        return self._model

    def transcribe(self, audio: bytes, filename: str) -> str:  # pragma: no cover
        model = self._load()
        suffix = Path(filename).suffix or ".wav"
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            tmp.write(audio)
            tmp_path = tmp.name
        try:
            segments, _ = model.transcribe(tmp_path)
            return " ".join(seg.text.strip() for seg in segments).strip()
        finally:
            Path(tmp_path).unlink(missing_ok=True)


def get_transcriber() -> Transcriber:
    """Build a Transcriber from settings.transcriber_provider (default local faster-whisper)."""
    provider = settings.transcriber_provider
    if provider == "faster-whisper":
        return FasterWhisperTranscriber(settings.whisper_model)
    raise ValueError(f"unknown transcriber provider: {provider}")
