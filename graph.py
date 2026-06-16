from langgraph.graph import END, START, StateGraph

from nodes import research_node, review_node, script_node, strategy_node
from state import VSLState


def build_graph():
    graph = StateGraph(VSLState)

    graph.add_node("research", research_node)
    graph.add_node("strategy", strategy_node)
    graph.add_node("script", script_node)
    graph.add_node("review", review_node)

    graph.add_edge(START, "research")
    graph.add_edge("research", "strategy")
    graph.add_edge("strategy", "script")
    graph.add_edge("script", "review")
    graph.add_edge("review", END)

    return graph.compile()


app = build_graph()
