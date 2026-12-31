from typing import TypedDict

class RAGState(TypedDict):

    question: str
    repository: str
    commit_sha: str
    top_k: int

    retrieved_chunks: list
    
    has_evidence: bool
    evidence_reason: str

    answer: str
    answer_valid: bool

    sources: list
