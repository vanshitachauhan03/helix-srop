from pathlib import Path
import re


def extract_metadata(file_path: Path, text: str) -> dict:
    metadata = {
        "source": file_path.name,
        "title": file_path.stem.replace("-", " ").replace("_", " ").title(),
        "product_area": file_path.stem.replace("-", "_").replace(" ", "_").lower(),
    }

    frontmatter_match = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    if not frontmatter_match:
        return metadata

    frontmatter = frontmatter_match.group(1)
    for line in frontmatter.splitlines():
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip()
        if key in {"title", "product_area"} and value:
            metadata[key] = value

    return metadata
