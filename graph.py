from langgraph.graph import END, START, StateGraph

from nodes import coordinator_node, research_node, audience_offer_node, script_node
from state import VSLState


def build_graph():
    graph = StateGraph(VSLState)

    graph.add_node("coordinator", coordinator_node)
    graph.add_node("research", research_node)
    graph.add_node("audience_offer", audience_offer_node)
    graph.add_node("script", script_node)

    graph.add_edge(START, "coordinator")
    graph.add_edge("coordinator", "research")
    graph.add_edge("research", "audience_offer")
    graph.add_edge("audience_offer", "script")
    graph.add_edge("script", END)

    return graph.compile()


app = build_graph()
