from app.github.repository_loader import (
    parse_url,
    get_repo_files
)

repo_url = "https://github.com/anurag433/RestaurantAI-Agent"

owner, repo_name = parse_url(repo_url)
files = get_repo_files(owner, repo_name)
print("Total files:", len(files))
print("\nRepository Files:\n")

for file in files[:20]:

    print("Path:", file["path"])
    print("SHA:", file["sha"])
    print("Size:", file["size"])
    print("-" * 40)