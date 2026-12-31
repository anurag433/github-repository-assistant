from github import Github, GithubException
from urllib.parse import urlparse
from pathlib import PurePosixPath

MAX_FILE_SIZE = 500 * 1024
ALLOWED_EXTENSIONS = {
    ".py", ".js", ".jsx", ".ts", ".tsx",
    ".java", ".cpp", ".c", ".h",
    ".html", ".css", ".json",
    ".md", ".txt", ".yml", ".yaml",
    ".sql", ".xml", ".toml"
}

IGNORED_DIRECTORIES = {
    ".git",
    "node_modules",
    "venv",
    ".venv",
    "__pycache__",
    "dist",
    "build",
    "coverage"
}

IGNORED_FILES = {
    ".env",
    ".env.local",
    ".env.production",
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml"
}


def parse_url(repo_url):

    parsed_url = urlparse(repo_url)

    if parsed_url.hostname not in ["github.com", "www.github.com"]:
        raise ValueError("invalid github url")

    path_parts = parsed_url.path.strip("/").split("/")

    if len(path_parts) != 2:
        raise ValueError("invalid repository URL")

    owner = path_parts[0]
    repo_name = path_parts[1]

    if repo_name.endswith(".git"):
        repo_name = repo_name[:-4]

    return owner, repo_name

def should_include_file(file_path):

    path = PurePosixPath(file_path)

    if any(part in IGNORED_DIRECTORIES for part in path.parts):
        return False
    
    if path.name in IGNORED_FILES:
        return False

    if any(part.startswith(".") for part in path.parts):
        return False

    if path.suffix.lower() not in ALLOWED_EXTENSIONS:
        return False

    return True

def load_repository(repo_url):
    owner, repo_name = parse_url(repo_url)

    github = Github()
    repo = github.get_repo(f"{owner}/{repo_name}")
    branch = repo.get_branch(repo.default_branch)
    commit = branch.commit
    commit_sha = commit.sha
    tree_sha = commit.commit.tree.sha

    tree = repo.get_git_tree(
        tree_sha,
        recursive=True
    )
    if tree.truncated:
        raise ValueError(
            "Repository tree is too large for this loader version"
        )
    files = []

    for item in tree.tree:
        if item.type != "blob":
            continue
        if not should_include_file(item.path):
            continue

        if item.size is None or item.size > MAX_FILE_SIZE:
            continue

        try:
            file_data = repo.get_contents(
                item.path,
                ref=commit_sha
            )
            if isinstance(file_data, list):
                continue
            content = file_data.decoded_content.decode("utf-8")

        except UnicodeDecodeError:
            continue
        except GithubException as error:
            print(f"Could not retrieve {item.path}: {error}")
            continue

        files.append({
            "path": item.path,
            "sha": item.sha,
            "size": item.size,
            "content": content
        })
    return {
        "repository": repo.full_name,
        "description": repo.description,
        "default_branch": repo.default_branch,
        "commit_sha": commit_sha,
        "total_files": len(files),
        "files": files
    }


def get_repo_info(owner, repo):

    github = Github()
    repo = github.get_repo(f"{owner}/{repo}")

    repo_info = {
        "name": repo.name,
        "full_name": repo.full_name,
        "description": repo.description,
        "default_branch": repo.default_branch,
        "language": repo.language,
        "stars": repo.stargazers_count,
        "forks": repo.forks_count,
        "url": repo.html_url
    }
    return repo_info

def get_repo_tree(owner, repo_name):

    github = Github()

    repo = github.get_repo(f"{owner}/{repo_name}")
    branch = repo.get_branch(repo.default_branch)

    commit = branch.commit
    tree_sha = commit.commit.tree.sha
    tree = repo.get_git_tree(tree_sha, recursive=True)

    return tree

def get_repo_files(owner, repo_name):
    tree = get_repo_tree(owner, repo_name)
    files = []
    for item in tree.tree:
        if item.type == "blob":
            if should_include_file(item.path):
                if item.size is not None and item.size <= MAX_FILE_SIZE:
                    files.append({
                        "path": item.path,
                        "sha": item.sha,
                        "size": item.size
                    })
    return files

def get_repo_content(owner, repo_name, file_path):

    github = Github()

    repo = github.get_repo(f"{owner}/{repo_name}")
    file_content = repo.get_contents(
        file_path,
        ref= repo.default_branch
    )
    if isinstance(file_content, list):
        raise ValueError("The provided path is a directory")
    try:
        content = file_content.decoded_content.decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError("This file is not valid UTF-8 text")

    return content

def get_repository_details(repo_url):
    owner, repo_name = parse_url(repo_url)

    github = Github()
    repo = github.get_repo(f"{owner}/{repo_name}")

    branch = repo.get_branch(repo.default_branch)
    return {
        "repository": repo.full_name,
        "commit_sha": branch.commit.sha
    }