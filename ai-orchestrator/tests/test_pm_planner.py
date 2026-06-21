from app.agents.pm.planner import FakePlanner
from app.agents.pm.schema import Epic, Requirement


def test_fake_planner_returns_canned_and_records_calls():
    reqs = [Requirement(id="R1", text="login")]
    epics = [Epic(title="Auth")]
    p = FakePlanner(requirements=reqs, epics=epics)
    assert p.extract_requirements("some prd") == reqs
    assert p.generate_epics(reqs) == epics
    assert p.calls[0][0] == "extract"
    assert p.calls[1][0] == "generate"


def test_fake_planner_defaults_to_empty():
    p = FakePlanner()
    assert p.extract_requirements("x") == []
    assert p.generate_epics([]) == []
