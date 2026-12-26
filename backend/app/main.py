from fastapi import FastAPI
from pydantic import BaseModel

from app.github.repository_loader import load_repository

app = FastAPI()

class RepositoryRequest(BaseModel):
    repo_url: str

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
