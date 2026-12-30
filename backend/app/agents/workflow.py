from langgraph.graph import StateGraph, START, END
from app.agents.state import RAGState
from app.agents.nodes import retrieve_code, check_evidence, route_after_evidence, fallback_response

def build_rag_workflow():

    builder = StateGraph(RAGState)

    builder.add_node( "retrieve_code", retrieve_code )
    builder.add_node("check_evidence", check_evidence)
    builder.add_node("fallback_response", fallback_response)

    builder.add_edge( START, "retrieve_code")
    builder.add_edge("retrieve_code", "check_evidence")
    builder.add_conditional_edges(
        "check_evidence",
        route_after_evidence,
        {
            "generate_answer" : "generate_answer",
            "fallback": "fallback"
        }
    )
    builder.add_edge("fallback",END)

    graph = builder.compile()

    return graph
