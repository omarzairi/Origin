from app.agents.meeting.schema import ActionItem, MeetingExtraction, MeetingProposal


def test_action_item_defaults():
    a = ActionItem(task="ship the API")
    assert a.owner is None
    assert a.context == ""


def test_extraction_list_defaults_are_independent():
    e1 = MeetingExtraction()
    e2 = MeetingExtraction()
    e1.risks.append("slip")
    assert e2.risks == []  # default_factory, not a shared list


def test_proposal_nests_action_items():
    p = MeetingProposal(
        org_id="default",
        source="transcript",
        transcript_chars=42,
        summary="sprint planning",
        action_items=[ActionItem(task="write tests", owner="omar")],
        decisions=["use faster-whisper"],
    )
    assert p.action_items[0].owner == "omar"
    assert p.decisions == ["use faster-whisper"]
    assert p.topics == []
