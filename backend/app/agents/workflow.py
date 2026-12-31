from langgraph.graph import StateGraph, START, END
from app.agents.state import RAGState
from app.agents.nodes import retrieve_code, check_evidence, route_after_evidence, fallback_response,generate_answer, validate_answer, final_response

def build_rag_workflow():

    builder = StateGraph(RAGState)

    builder.add_node( "retrieve_code", retrieve_code )
    builder.add_node("check_evidence", check_evidence)
    builder.add_node("generate_answer", generate_answer)
    builder.add_node("validate_answer", validate_answer)
    builder.add_node("fallback", fallback_response)
    builder.add_node("final_response", final_response)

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
    builder.add_edge("generate_answer", "validate_answer")
    builder.add_edge("validate_answer", "final_response")
    builder.add_edge("fallback", "final_response")
    builder.add_edge("final_response", END)

    graph = builder.compile()

    return graph
