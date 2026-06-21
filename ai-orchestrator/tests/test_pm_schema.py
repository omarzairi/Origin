from app.agents.pm.schema import (
    BacklogProposal,
    Epic,
    EpicList,
    Requirement,
    RequirementList,
    Story,
)


def test_requirement_defaults_to_functional():
    r = Requirement(id="R1", text="users can log in")
    assert r.kind == "functional"


def test_story_and_epic_defaults():
    s = Story(title="Login")
    assert s.acceptance_criteria == [] and s.subtasks == []
    e = Epic(title="Auth")
    assert e.priority is None and e.stories == []


def test_backlog_proposal_nests_epics():
    proposal = BacklogProposal(
        org_id="default",
        source="text",
        requirement_count=1,
        epics=[Epic(title="Auth", stories=[Story(title="Login",
                  acceptance_criteria=["valid creds → 200"], subtasks=["hash pw"])])],
    )
    assert proposal.epics[0].stories[0].acceptance_criteria == ["valid creds → 200"]
    assert proposal.model_dump()["requirement_count"] == 1


def test_structured_output_wrappers():
    assert RequirementList(requirements=[Requirement(id="R1", text="x")]).requirements
    assert EpicList(epics=[Epic(title="E")]).epics
