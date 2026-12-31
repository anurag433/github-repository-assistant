from app.rag.embeddings import generate_embedding
from app.rag.vector_store import search_chunks
from app.rag.prompt import build_prompt
from app.rag.llm import generate_response

def retrieve_code(state):

    question = state["question"]
    query_embedding = generate_embedding(question)

    namespace = (
        f"{state['repository'].replace('/', '-')}-"
        f"{state['commit_sha'][:12]}"
    )

    retrieved_chunks = search_chunks(
        query_embedding=query_embedding,
        namespace=namespace,
        top_k=state["top_k"]
    )

    return {
        "retrieved_chunks": retrieved_chunks
    }


def check_evidence(state):

    retrieved_chunks = state["retrieved_chunks"]
    if not retrieved_chunks:
        return {
            "has_evidence": False,
            "evidence_reason": (
                "No repository code chunks were retrieved."
            )
        }
    
    valid_chunks = [
        chunk
        for chunk in retrieved_chunks
        if chunk.get("content", "").strip()
    ]

    if not valid_chunks:
        return {
            "has_evidence": False,
            "evidence_reason": (
                "Retrieved chunks contain no usable code."
            )
        }
    return {
        "has_evidence": True,
        "evidence_reason": (
            f"Retrieved {len(valid_chunks)} usable code chunks. "
            "Detailed relevance validation is still required."
        )
    }

def route_after_evidence(state):
    if state["has_evidence"]:
        return "generate_answer"
    return "fallback"

def fallback_response(state):
    return {
        "answer": (
            "I could not find sufficient usable evidence "
            "in the indexed repository to answer this question."
        ),
        "sources": [],
        "answer_valid": False
    }


def generate_answer(state):

    question = state["question"]
    retrieved_chunks = state["retrieved_chunks"]

    prompt = build_prompt(
        question=question,
        retrieved_chunks=retrieved_chunks
    )
    answer = generate_response(prompt)
    sources = []

    for chunk in retrieved_chunks:
        sources.append({
            "file_path": chunk["file_path"],
            "chunk_index": chunk["chunk_index"],
            "score": chunk["score"]
        })
    return {
        "answer": answer,
        "sources": sources
    }

def validate_answer(state):
    answer = state["answer"]
    sources = state["sources"]

    if not answer or not answer.strip():
        return {
            "answer_valid": False,
            "answer": "I could not generate a reliable answer.",
            "sources": []
        }
    if not sources:
        return {
            "answer_valid": False,
            "answer": (
                "I could not verify the answer using "
                "the retrieved repository sources."
            ),
            "sources": []
        }
    return {
        "answer_valid": True
    }


def final_response(state):
    return {
        "answer": state["answer"],
        "sources": state["sources"],
        "answer_valid": state.get("answer_valid", False),
        "evidence_reason": state.get("evidence_reason", "")
    }
