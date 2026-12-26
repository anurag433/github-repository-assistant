from github import Github
from urllib.parse import urlparse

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
