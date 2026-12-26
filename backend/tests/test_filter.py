from app.github.repository_loader import should_include_file
test_files = [
    "app/main.py",
    "app/auth.py",
    "README.md",
    "frontend/App.jsx",
    "node_modules/react/index.js",
    "venv/Lib/site-packages/test.py",
    ".env",
    ".github/workflows/deploy.yml",
    "package-lock.json",
    "images/logo.png",
    "dist/bundle.js",
    "database/schema.sql"
]
for file_path in test_files:
    result = should_include_file(file_path)
    if result:
        status = "INCLUDED"
    else:
        status = "IGNORED"

    print(f"{status}: {file_path}")