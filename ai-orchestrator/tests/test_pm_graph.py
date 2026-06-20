from app.agents.pm.graph import run_pm_agent
from app.agents.pm.planner import FakePlanner
from app.agents.pm.schema import BacklogProposal, Epic, Requirement, Story


def test_run_pm_agent_assembles_proposal():
    reqs = [Requirement(id="R1", text="login"), Requirement(id="R2", text="logout")]
    epics = [Epic(title="Auth", stories=[Story(title="Login", acceptance_criteria=["ok"])])]
    planner = FakePlanner(requirements=reqs, epics=epics)

    proposal = run_pm_agent(planner, "default", "  a prd  ", "text")

    assert isinstance(proposal, BacklogProposal)
    assert proposal.org_id == "default"
    assert proposal.source == "text"
    assert proposal.requirement_count == 2
    assert proposal.epics[0].stories[0].title == "Login"
    # ingest stripped the text before extraction
    assert planner.calls[0] == ("extract", "a prd")


def test_run_pm_agent_empty_requirements_yields_zero_count():
    proposal = run_pm_agent(FakePlanner(), "acme", "prd", "file:f1")
    assert proposal.requirement_count == 0
    assert proposal.epics == []
    assert proposal.source == "file:f1"
