from app.github.repository_loader import (
    parse_url,
    get_repo_files,
    get_repo_content
)

repo_url = "https://github.com/anurag433/RestaurantAI-Agent"

owner, repo_name = parse_url(repo_url)
files = get_repo_files(owner, repo_name)

python_files = [
    file for file in files
    if file["path"].endswith(".py")
]

if not python_files:
    print("No Python files found")

else:
    selected_file = python_files[0]

    print("Selected file:", selected_file["path"])
    content = get_repo_content(
        owner,
        repo_name,
        selected_file["path"]
    )
    print("\n----- FILE CONTENT -----\n")
    print(content)