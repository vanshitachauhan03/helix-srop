from __future__ import annotations

import hashlib
import re
from pathlib import Path


FRONTMATTER_RE = re.compile(r"^---\n(.*?)\n---\n", re.DOTALL)


def parse_frontmatter(text: str) -> tuple[dict, str]:
    match = FRONTMATTER_RE.match(text)
    if not match:
        return {}, text

    raw = match.group(1)
    body = text[match.end():]
    metadata: dict[str, str] = {}

    for line in raw.splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            metadata[key.strip()] = value.strip()

    return metadata, body


def stable_chunk_id(source: str, heading: str, idx: int, text: str) -> str:
    payload = f"{source}:{heading}:{idx}:{text}".encode("utf-8")
    return f"chunk_{hashlib.sha256(payload).hexdigest()[:16]}"


def chunk_markdown_file(path: Path) -> list[dict]:
    raw = path.read_text(encoding="utf-8")
    frontmatter, body = parse_frontmatter(raw)

    title = frontmatter.get("title", path.stem.replace("-", " ").title())
    product_area = frontmatter.get("product_area", path.stem.replace("-", "_"))

    lines = body.splitlines()
    chunks: list[dict] = []
    current_heading = title
    buffer: list[str] = []

    def flush(idx: int) -> None:
        text = "\n".join(buffer).strip()
        if not text:
            return
        chunks.append(
            {
                "chunk_id": stable_chunk_id(path.name, current_heading, idx, text),
                "text": text,
                "source": path.name,
                "metadata": {
                    "title": title,
                    "product_area": product_area,
                    "heading": current_heading,
                },
            }
        )

    idx = 0
    for line in lines:
        if line.startswith("#"):
            flush(idx)
            idx += 1
            buffer.clear()
            current_heading = line.lstrip("#").strip() or current_heading
            continue

        buffer.append(line)
        if len("\n".join(buffer)) > 900:
            flush(idx)
            idx += 1
            buffer.clear()

    flush(idx)
    return chunks