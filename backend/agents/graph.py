"""LangGraph StateGraph wiring all 5 FreightAI agents."""
from langgraph.graph import END, StateGraph

from backend.agents.claim_agent import claim_agent
from backend.agents.governance_agent import governance_agent
from backend.agents.inspector_agent import inspector_agent
from backend.agents.inventory_agent import inventory_agent
from backend.agents.policy_agent import policy_agent
from backend.agents.state import FreightState


def _should_continue(state: FreightState) -> str:
    """Route to END early if a critical error occurred in InspectorAgent."""
    if state.get("errors") and not state.get("damage_assessment"):
        return "end"
    return "continue"


def build_graph() -> StateGraph:
    graph = StateGraph(FreightState)

    graph.add_node("inspector", inspector_agent)
    graph.add_node("policy", policy_agent)
    graph.add_node("inventory", inventory_agent)
    graph.add_node("claim", claim_agent)
    graph.add_node("governance", governance_agent)

    graph.set_entry_point("inspector")

    graph.add_conditional_edges(
        "inspector",
        _should_continue,
        {"continue": "policy", "end": END},
    )
    graph.add_edge("policy", "inventory")
    graph.add_edge("inventory", "claim")
    graph.add_edge("claim", "governance")
    graph.add_edge("governance", END)

    return graph


freight_graph = build_graph().compile()
