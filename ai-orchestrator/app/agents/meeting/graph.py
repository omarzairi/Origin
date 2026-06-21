from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.agents.meeting.analyzer import MeetingAnalyzer
from app.agents.meeting.schema import MeetingExtraction, MeetingProposal


class MeetingState(TypedDict):
    org_id: str
    source: str
    transcript: str
    extraction: MeetingExtraction | None
    proposal: MeetingProposal | None


def build_meeting_agent(analyzer: MeetingAnalyzer) -> CompiledStateGraph:
    """Compile the meeting agent graph: ingest -> analyze -> assemble."""

    def ingest(state: MeetingState) -> dict:
        return {"transcript": state["transcript"].strip()}

    def analyze(state: MeetingState) -> dict:
        return {"extraction": analyzer.analyze(state["transcript"])}

    def assemble(state: MeetingState) -> dict:
        # state["transcript"] is already stripped by the ingest node
        ext = state["extraction"]
        proposal = MeetingProposal(
            org_id=state["org_id"],
            source=state["source"],
            transcript_chars=len(state["transcript"]),
            summary=ext.summary,
            action_items=ext.action_items,
            decisions=ext.decisions,
            risks=ext.risks,
            topics=ext.topics,
        )
        return {"proposal": proposal}

    graph = StateGraph(MeetingState)
    graph.add_node("ingest", ingest)
    graph.add_node("analyze", analyze)
    graph.add_node("assemble", assemble)
    graph.add_edge(START, "ingest")
    graph.add_edge("ingest", "analyze")
    graph.add_edge("analyze", "assemble")
    graph.add_edge("assemble", END)
    return graph.compile()


def run_meeting_agent(
    analyzer: MeetingAnalyzer, org_id: str, transcript: str, source: str
) -> MeetingProposal:
    """Run the meeting agent graph end-to-end and return the assembled proposal."""
    agent = build_meeting_agent(analyzer)
    final = agent.invoke(
        {
            "org_id": org_id,
            "source": source,
            "transcript": transcript,
            "extraction": None,
            "proposal": None,
        }
    )
    return final["proposal"]
