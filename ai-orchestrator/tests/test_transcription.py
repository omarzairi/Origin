import pytest

from app.agents.transcription import FakeTranscriber, get_transcriber


def test_fake_returns_canned_and_records_calls():
    t = FakeTranscriber("hello world")
    out = t.transcribe(b"\x00\x01", "meeting.wav")
    assert out == "hello world"
    assert t.calls == [(b"\x00\x01", "meeting.wav")]


def test_factory_unknown_provider_raises(monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "transcriber_provider", "nope")
    with pytest.raises(ValueError, match="nope"):
        get_transcriber()


def test_factory_default_builds_faster_whisper(monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "transcriber_provider", "faster-whisper")
    # Does not load a model — construction is lazy.
    t = get_transcriber()
    assert t.__class__.__name__ == "FasterWhisperTranscriber"
