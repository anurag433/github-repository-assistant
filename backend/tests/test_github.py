from app.github.repository_loader import (
    parse_url,
    get_repo_info
)

repo_url = "https://github.com/anurag433/RestaurantAI-Agent"

owner, repo_name = parse_url(repo_url)

print("Owner:", owner)
print("Repository:", repo_name)

repo_info = get_repo_info(owner, repo_name)

print("\nRepository Information")

for key, value in repo_info.items():
    print(f"{key}: {value}")