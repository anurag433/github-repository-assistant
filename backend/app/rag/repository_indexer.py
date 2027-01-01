
from app.rag.chunking import chunk_repository
from app.rag.embeddings import generate_embeddings
from app.rag.vector_store import store_chunks, is_repository_indexed

def ensure_repository_indexed(repo_url):

    result = chunk_repository(
        repo_url=repo_url,
        chunk_size=1000,
        overlap=150
    )

    repository = result["repository"]
    commit_sha = result["commit_sha"]

    indexed = is_repository_indexed(
        repository=repository,
        commit_sha=commit_sha
    )

    if indexed:
        return {
            "repository": repository,
            "commit_sha": commit_sha,
            "indexed": True,
            "message": "Repository is already indexed."
        }

    chunks = result["chunks"]

    if not chunks:
        raise ValueError("No eligible code chunks found.")

    texts = [chunk["content"] for chunk in chunks]

    embeddings = generate_embeddings(texts)

    storage_result = store_chunks(
        chunks=chunks,
        embeddings=embeddings,
        repository=repository,
        commit_sha=commit_sha
    )

    return {
        "repository": repository,
        "commit_sha": commit_sha,
        "indexed": True,
        "total_chunks": len(chunks),
        "total_vectors": storage_result["total_vectors"],
        "namespace": storage_result["namespace"],
        "message": "Repository indexed successfully."
    }
