from app.agents.meeting.analyzer import FakeMeetingAnalyzer
from app.agents.meeting.schema import ActionItem, MeetingExtraction


def test_fake_returns_canned_and_records_calls():
    canned = MeetingExtraction(
        summary="planning",
        action_items=[ActionItem(task="write spec", owner="omar")],
        decisions=["ship friday"],
    )
    analyzer = FakeMeetingAnalyzer(canned)

    result = analyzer.analyze("some transcript")

    assert result.summary == "planning"
    assert result.action_items[0].owner == "omar"
    assert analyzer.calls == ["some transcript"]


def test_fake_defaults_to_empty_extraction():
    assert FakeMeetingAnalyzer().analyze("x").action_items == []


def test_fake_deep_copy_isolates_stored_extraction():
    canned = MeetingExtraction(decisions=["original"])
    analyzer = FakeMeetingAnalyzer(canned)
    result = analyzer.analyze("t")
    result.decisions.append("mutated")  # mutate the returned copy
    assert analyzer.analyze("t").decisions == ["original"]  # stored extraction unchanged
