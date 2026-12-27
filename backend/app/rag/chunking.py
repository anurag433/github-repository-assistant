from app.github.repository_loader import load_repository

def chunk_text(text, chunk_size=1000, overlap=150):

    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than 0")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be >= 0 and smaller than chunk_size")

    if not text or not text.strip():
        return []

    lines = text.splitlines()
    chunks = []

    current_lines = []
    current_size = 0

    for line in lines:

        if len(line) > chunk_size:
            if current_lines:
                chunks.append("\n".join(current_lines))

                current_lines = []
                current_size = 0

            for start in range(0, len(line), chunk_size):
                chunks.append(line[start:start + chunk_size])

            continue

        line_size = len(line) + 1

        if current_size + line_size > chunk_size:

            if current_lines:
                chunks.append("\n".join(current_lines))

            overlap_lines = []
            overlap_size = 0

            for previous_line in reversed(current_lines):
                previous_size = len(previous_line) + 1
                if overlap_size + previous_size > overlap:
                    break

                overlap_lines.insert(0, previous_line)
                overlap_size += previous_size

            current_lines = overlap_lines
            current_size = overlap_size

        current_lines.append(line)
        current_size += line_size

    if current_lines:
        chunks.append("\n".join(current_lines))

    return [chunk for chunk in chunks if chunk.strip()]

def chunk_repository(repo_url, chunk_size=1000, overlap=150):
    
    repository_data = load_repository(repo_url)
    all_chunks = []

    for file in repository_data["files"]:

        file_path = file["path"]
        file_content = file["content"]

        file_chunks = chunk_text(
            text=file_content,
            chunk_size=chunk_size,
            overlap=overlap
        )

        for index, content in enumerate(file_chunks):

            all_chunks.append({
                "chunk_id": f"{file_path}_{index}",
                "file_path": file_path,
                "file_sha": file["sha"],
                "chunk_index": index,
                "content": content
            })

    return {
        "repository": repository_data["repository"],
        "description": repository_data["description"],
        "default_branch": repository_data["default_branch"],
        "commit_sha": repository_data["commit_sha"],
        "total_files": repository_data["total_files"],
        "total_chunks": len(all_chunks),
        "chunks": all_chunks
    }
