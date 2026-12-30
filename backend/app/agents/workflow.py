from langgraph.graph import StateGraph, START, END
from app.agents.state import RAGState
from app.agents.nodes import retrieve_code

def build_rag_workflow():

    builder = StateGraph(RAGState)

    builder.add_node( "retrieve_code", retrieve_code )

    builder.add_edge( START, "retrieve_code")
    builder.add_edge("retrieve_code",END)

    graph = builder.compile()

    return graph
