from app.agents.meeting.analyzer import FakeMeetingAnalyzer
from app.agents.meeting.graph import run_meeting_agent
from app.agents.meeting.schema import ActionItem, MeetingExtraction


def test_run_assembles_proposal_from_extraction():
    analyzer = FakeMeetingAnalyzer(
        MeetingExtraction(
            summary="sprint planning",
            action_items=[ActionItem(task="write tests", owner="omar")],
            decisions=["ship friday"],
            risks=["scope creep"],
            topics=["capacity"],
        )
    )

    proposal = run_meeting_agent(analyzer, "default", "  long transcript  ", "transcript")

    assert proposal.org_id == "default"
    assert proposal.source == "transcript"
    assert proposal.transcript_chars == len("long transcript")  # trimmed in ingest
    assert proposal.summary == "sprint planning"
    assert proposal.action_items[0].task == "write tests"
    assert proposal.decisions == ["ship friday"]
    assert analyzer.calls == ["long transcript"]


def test_run_with_empty_extraction_still_assembles():
    analyzer = FakeMeetingAnalyzer()
    proposal = run_meeting_agent(analyzer, "org1", "hi", "audio:m.wav")
    assert proposal.source == "audio:m.wav"
    assert proposal.action_items == []
    assert analyzer.calls == ["hi"]
