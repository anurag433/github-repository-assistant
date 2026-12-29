from fastapi import FastAPI
from pydantic import BaseModel

from app.github.repository_loader import load_repository
from app.rag.chunking import chunk_repository
from app.rag.embeddings import generate_embeddings, generate_embedding
from app.rag.vector_store import store_chunks, search_chunks
from app.rag.prompt import build_prompt
from app.rag.llm import generate_response

app = FastAPI(title="GitHub Repository Assistant")

class RepositoryRequest(BaseModel):
    repo_url: str

class SearchRequest(BaseModel):
    repository: str
    commit_sha: str
    question: str
    top_k: int = 5
class AskRequest(BaseModel):
    repository: str
    commit_sha: str
    question: str
    top_k: int = 5

@app.get("/")
def home():
    return {
        "message": "GitHub Repository Assistant API is running!"
    }

@app.post("/analyze-repository")
def analyze_repository(request: RepositoryRequest):

    result = load_repository(request.repo_url)

    files = []

    for file in result["files"]:
        files.append({
            "path": file["path"],
            "sha": file["sha"],
            "size": file["size"]
        })

    return {
        "repository": result["repository"],
        "description": result["description"],
        "default_branch": result["default_branch"],
        "commit_sha": result["commit_sha"],
        "total_files": result["total_files"],
        "files": files
    }

@app.post("/chunk-repository")
def chunk_repo(request: RepositoryRequest):
    result = chunk_repository(
        repo_url=request.repo_url,
        chunk_size=1000,
        overlap=150
    )

    return {
        "repository": result["repository"],
        "description": result["description"],
        "default_branch": result["default_branch"],
        "commit_sha": result["commit_sha"],
        "total_files": result["total_files"],
        "total_chunks": result["total_chunks"],
        "chunks": result["chunks"][:3]
    }

@app.post("/index-repository")
def index_repository(request: RepositoryRequest):

    result = chunk_repository(
        repo_url=request.repo_url,
        chunk_size=1000,
        overlap=150
    )
    chunks = result["chunks"]

    if not chunks:
        return {"message": "No code chunks found."}
    texts = [
        chunk["content"]
        for chunk in chunks
    ]

    embeddings = generate_embeddings(texts)

    storage_result = store_chunks(
        chunks=chunks,
        embeddings=embeddings,
        repository=result["repository"],
        commit_sha=result["commit_sha"]
    )

    return {
        "message": "Repository indexed successfully!",
        "repository": result["repository"],
        "total_files": result["total_files"],
        "total_chunks": result["total_chunks"],
        "total_vectors": storage_result["total_vectors"],
        "namespace": storage_result["namespace"]
    }


@app.post("/search-repository")
def search_repository(request: SearchRequest):

    query_embedding = generate_embedding(request.question)
    namespace = (
        f"{request.repository.replace('/', '-')}-"
        f"{request.commit_sha[:12]}"
    )
    results = search_chunks(
        query_embedding=query_embedding,
        namespace=namespace,
        top_k=request.top_k
    )
    return {
        "question": request.question,
        "repository": request.repository,
        "total_results": len(results),
        "results": results
    }

@app.post("/ask-repository")
def ask_repository(request: AskRequest):

    query_embedding = generate_embedding(request.question)
    namespace = (
        f"{request.repository.replace('/', '-')}-"
        f"{request.commit_sha[:12]}"
    )
    retrieved_chunks = search_chunks(
        query_embedding=query_embedding,
        namespace=namespace,
        top_k=request.top_k
    )
    if not retrieved_chunks:
        return {
            "question": request.question,
            "repository": request.repository,
            "answer": (
                "I could not find relevant information "
                "in the indexed repository."
            ),
            "sources": []
        }

    prompt = build_prompt(
        question=request.question,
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
        "question": request.question,
        "repository": request.repository,
        "answer": answer,
        "sources": sources
    }