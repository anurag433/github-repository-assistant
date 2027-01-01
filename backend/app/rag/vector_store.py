import os
from dotenv import load_dotenv
from pinecone import Pinecone, ServerlessSpec
import hashlib

load_dotenv()

INDEX_NAME = os.getenv(
    "PINECONE_INDEX_NAME",
    "github-repository-assistant"
)

VECTOR_DIMENSION = 384

def get_pinecone_client():

    api_key = os.getenv("PINECONE_API_KEY")

    if not api_key:
        raise ValueError("PINECONE_API_KEY is missing in .env")

    return Pinecone(api_key=api_key)


def is_repository_indexed(repository, commit_sha):
    index = get_pinecone_index()

    namespace = (
        f"{repository.replace('/', '-')}-"
        f"{commit_sha[:12]}"
    )

    stats = index.describe_index_stats()
    namespace_stats = stats.namespaces.get(namespace)

    if namespace_stats and namespace_stats.vector_count > 0:
        return True

    return False

def create_index():

    pc = get_pinecone_client()

    cloud = os.getenv("PINECONE_CLOUD")
    region = os.getenv("PINECONE_REGION")

    if not cloud or not region:
        raise ValueError("PINECONE_CLOUD or PINECONE_REGION is missing")

    existing_indexes = pc.list_indexes().names()

    if INDEX_NAME in existing_indexes:
        print(f"Index '{INDEX_NAME}' already exists.")
        return

    pc.create_index(
        name=INDEX_NAME,
        dimension=VECTOR_DIMENSION,
        metric="cosine",
        spec=ServerlessSpec(
            cloud=cloud,
            region=region
        )
    )

    print(f"Index '{INDEX_NAME}' creation requested.")


def get_pinecone_index():

    pc = get_pinecone_client()

    if INDEX_NAME not in pc.list_indexes().names():
        raise ValueError(
            f"Index '{INDEX_NAME}' does not exist. Create it first."
        )

    return pc.Index(INDEX_NAME)

def store_chunks(chunks, embeddings, repository, commit_sha):

    if len(chunks) != len(embeddings):
        raise ValueError("Chunks and embeddings count must match")

    index = get_pinecone_index()
    namespace = f"{repository.replace('/', '-')}-{commit_sha[:12]}"
    vectors = []

    for chunk, embedding in zip(chunks, embeddings):
        unique_key = (
            f"{repository}:{commit_sha}:"
            f"{chunk['file_path']}:{chunk['chunk_index']}"
        )

        vector_id = hashlib.sha256(
            unique_key.encode("utf-8")
        ).hexdigest()

        vectors.append({
            "id": vector_id,
            "values": embedding,
            "metadata": {
                "repository": repository,
                "commit_sha": commit_sha,
                "file_path": chunk["file_path"],
                "chunk_index": chunk["chunk_index"],
                "content": chunk["content"]
            }
        })
    for start in range(0, len(vectors), 100):
        batch = vectors[start:start + 100]
        index.upsert(
            vectors=batch,
            namespace=namespace
        )
    return {
        "repository": repository,
        "namespace": namespace,
        "total_vectors": len(vectors)
    }

def search_chunks(query_embedding, namespace, top_k=5):

    index = get_pinecone_index()
    results = index.query(
        vector=query_embedding,
        top_k=top_k,
        namespace=namespace,
        include_metadata=True
    )

    matched_chunks = []

    for match in results["matches"]:

        matched_chunks.append({
            "id": match["id"],
            "score": match["score"],
            "repository": match["metadata"]["repository"],
            "file_path": match["metadata"]["file_path"],
            "chunk_index": match["metadata"]["chunk_index"],
            "content": match["metadata"]["content"]
        })

    return matched_chunks
