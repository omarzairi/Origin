from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.agents.pm.planner import Planner
from app.agents.pm.schema import BacklogProposal, Epic, Requirement


class PMState(TypedDict):
    org_id: str
    source: str
    prd_text: str
    requirements: list[Requirement]
    epics: list[Epic]
    proposal: BacklogProposal | None


def build_pm_agent(planner: Planner) -> CompiledStateGraph:
    """Compile the PM agent graph: ingest -> extract -> generate -> assemble."""

    def ingest(state: PMState) -> dict:
        return {"prd_text": state["prd_text"].strip()}

    def extract(state: PMState) -> dict:
        return {"requirements": planner.extract_requirements(state["prd_text"])}

    def generate(state: PMState) -> dict:
        return {"epics": planner.generate_epics(state["requirements"])}

    def assemble(state: PMState) -> dict:
        proposal = BacklogProposal(
            org_id=state["org_id"],
            source=state["source"],
            requirement_count=len(state["requirements"]),
            epics=state["epics"],
        )
        return {"proposal": proposal}

    graph = StateGraph(PMState)
    graph.add_node("ingest", ingest)
    graph.add_node("extract", extract)
    graph.add_node("generate", generate)
    graph.add_node("assemble", assemble)
    graph.add_edge(START, "ingest")
    graph.add_edge("ingest", "extract")
    graph.add_edge("extract", "generate")
    graph.add_edge("generate", "assemble")
    graph.add_edge("assemble", END)
    return graph.compile()


def run_pm_agent(planner: Planner, org_id: str, prd_text: str, source: str) -> BacklogProposal:
    """Run the PM agent graph end-to-end and return the assembled proposal."""
    agent = build_pm_agent(planner)
    final = agent.invoke(
        {
            "org_id": org_id,
            "source": source,
            "prd_text": prd_text,
            "requirements": [],
            "epics": [],
            "proposal": None,
        }
    )
    return final["proposal"]
