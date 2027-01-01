from fastapi import FastAPI
from pydantic import BaseModel, Field, field_validator

from app.github.repository_loader import load_repository, get_repository_details
from app.rag.chunking import chunk_repository
from app.rag.embeddings import generate_embeddings, generate_embedding
from app.rag.vector_store import store_chunks, search_chunks
from app.rag.prompt import build_prompt
from app.rag.llm import generate_response
from app.agents.workflow import build_rag_workflow
from app.rag.repository_indexer import ensure_repository_indexed
from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Chat, Message

app = FastAPI(title="GitHub Repository Assistant")

class RepositoryRequest(BaseModel):
    repo_url: str

class SearchRequest(BaseModel):
    repository: str
    commit_sha: str
    question: str
    top_k: int = 5
class AskRepositoryRequest(BaseModel):
    repo_url: str
    question: str
class CreateChatRequest(BaseModel):
    repo_url: str
class SendMessageRequest(BaseModel):
    content: str = Field(
        min_length=1,
        max_length=10000
    )

    @field_validator("content")
    @classmethod
    def validate_content(cls, value: str):
        value = value.strip()

        if not value:
            raise ValueError("Message cannot be empty.")

        return value
    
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

rag_workflow = build_rag_workflow()

@app.post("/ask-repository")
def ask_repository(request: AskRepositoryRequest):

    repository_details = ensure_repository_indexed(
        repo_url=request.repo_url
    )
    initial_state = {
        "question": request.question,
        "repository": repository_details["repository"],
        "commit_sha": repository_details["commit_sha"],
        "top_k": 5,
        "retrieved_chunks": [],
        "has_evidence": False,
        "evidence_reason": "",
        "answer": "",
        "sources": [],
        "answer_valid": False
    }
    result = rag_workflow.invoke(initial_state)
    return {
        "repository": repository_details["repository"],
        "answer": result["answer"],
        "sources": result["sources"],
        "answer_valid": result["answer_valid"],
        "evidence_reason": result["evidence_reason"]
    }

@app.post("/chats")
def create_chat(
    request: CreateChatRequest,
    db: Session = Depends(get_db)
):
    
    repository_details = get_repository_details(
        request.repo_url
    )

    repository = repository_details["repository"]
    commit_sha = repository_details["commit_sha"]
    title = repository.split("/")[-1]

    new_chat = Chat(
        repository=repository,
        commit_sha=commit_sha,
        title=title
    )
    try:
        db.add(new_chat)
        db.commit()
        db.refresh(new_chat)
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to create chat."
        )
    return {
        "chat_id": str(new_chat.id),
        "repository": new_chat.repository,
        "title": new_chat.title,
        "commit_sha": new_chat.commit_sha
    }

@app.post("/chats/{chat_id}/messages")
def send_message(
    chat_id: str,
    request: SendMessageRequest,
    db: Session = Depends(get_db)
):
    chat = (
        db.query(Chat)
        .filter(Chat.id == chat_id)
        .first()
    )
    if not chat:
        raise HTTPException(
            status_code=404,
            detail="Chat not found."
        )
    user_message = Message(
        chat_id=chat.id,
        role="user",
        content=request.content
    )
    try:
        db.add(user_message)
        db.commit()
        db.refresh(user_message)
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to save user message."
        )
    try:
        repository_details = ensure_repository_indexed(
            repo_url=f"https://github.com/{chat.repository}"
        )

        chat.commit_sha = repository_details["commit_sha"]

        initial_state = {
            "question": request.content,
            "repository": chat.repository,
            "commit_sha": chat.commit_sha,
            "top_k": 5,
            "retrieved_chunks": [],
            "has_evidence": False,
            "evidence_reason": "",
            "answer": "",
            "sources": [],
            "answer_valid": False
        }
        result = rag_workflow.invoke(initial_state)
        assistant_message = Message(
            chat_id=chat.id,
            role="assistant",
            content=result["answer"]
        )

        db.add(assistant_message)
        db.commit()
        db.refresh(assistant_message)

        return {
            "chat_id": str(chat.id),
            "user_message": {
                "message_id": str(user_message.id),
                "content": user_message.content
            },
            "assistant_message": {
                "message_id": str(assistant_message.id),
                "content": assistant_message.content
            },
            "sources": result["sources"],
            "answer_valid": result["answer_valid"]
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=502,
            detail=(
                "Message was saved, but the assistant "
                "could not generate a response."
            )
        )
@app.get("/chats/{chat_id}")
def get_chat_history(
    chat_id: str,
    db: Session = Depends(get_db)
):
    chat = db.query(Chat).filter(
        Chat.id == chat_id
    ).first()

    if not chat:
        raise HTTPException(
            status_code=404,
            detail="Chat not found."
        )

    messages = (
        db.query(Message)
        .filter(Message.chat_id == chat.id)
        .order_by(
            Message.created_at.asc(),
            Message.id.asc()
        )
        .all()
    )

    return {
        "chat_id": str(chat.id),
        "repository": chat.repository,
        "title": chat.title,
        "commit_sha": chat.commit_sha,
        "messages": [
            {
                "message_id": str(message.id),
                "role": message.role,
                "content": message.content,
                "created_at": message.created_at
            }
            for message in messages
        ]
    }

@app.get("/chats")
def get_all_chats(db: Session = Depends(get_db)):
    chats = (
        db.query(Chat)
        .order_by(Chat.created_at.desc())
        .all()
    )
    return {
        "total_chats": len(chats),
        "chats": [
            {
                "chat_id": str(chat.id),
                "repository": chat.repository,
                "title": chat.title,
                "commit_sha": chat.commit_sha,
                "created_at": chat.created_at
            }
            for chat in chats
        ]
    }

@app.delete("/chats/{chat_id}")
def delete_chat(
    chat_id: str,
    db: Session = Depends(get_db)
):
    chat = (
        db.query(Chat)
        .filter(Chat.id == chat_id)
        .first()
    )

    if not chat:
        raise HTTPException(
            status_code=404,
            detail="Chat not found."
        )
    try:
        db.delete(chat)
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to delete chat."
        )
    return {
        "message": "Chat deleted successfully.",
        "chat_id": chat_id
    }