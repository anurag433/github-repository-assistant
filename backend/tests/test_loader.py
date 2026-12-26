from app.github.repository_loader import load_repository

repo_url = "https://github.com/anurag433/RestaurantAI-Agent"

try:

    result = load_repository(repo_url)

    print("\n===== REPOSITORY INFORMATION =====")

    print("Repository:", result["repository"])
    print("Description:", result["description"])
    print("Default Branch:", result["default_branch"])
    print("Commit SHA:", result["commit_sha"])

    print("\n===== FILE INFORMATION =====")

    print("Total Files:", result["total_files"])

    for file in result["files"][:5]:

        print("\nFile:", file["path"])
        print("Size:", file["size"])
        print("Content Preview:")
        print(file["content"][:300])
        print("-" * 50)


except Exception as error:

    print("Repository loading failed:", error)