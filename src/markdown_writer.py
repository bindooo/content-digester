import os
import re
from datetime import date


def _slugify(text: str, max_length: int = 80) -> str:
    slug = text.lower()
    slug = re.sub(r"[^\w\s-]", "", slug)
    slug = re.sub(r"[\s_]+", "-", slug).strip("-")
    return slug[:max_length]


def write_content_files(items: list[dict], config: dict) -> list[str]:
    """Write individual markdown files for each content item. Returns list of file paths."""
    output_dir = config["content"]["output_dir"]
    today = date.today().isoformat()
    written = []

    for item in items:
        source_type = "newsletters" if item["source"] == "newsletter" else "youtube"
        day_dir = os.path.join(output_dir, source_type, today)
        os.makedirs(day_dir, exist_ok=True)

        slug = _slugify(item["title"])
        if not slug:
            slug = f"item-{len(written)}"
        filepath = os.path.join(day_dir, f"{slug}.md")

        # Avoid overwriting if file already exists
        if os.path.exists(filepath):
            continue

        url_line = f'url: "{item.get("url", "")}"\n' if item.get("url") else ""

        content = (
            f"---\n"
            f'title: "{item["title"]}"\n'
            f"source: {item['source']}\n"
            f'author: "{item["author"]}"\n'
            f"date: {item['date']}\n"
            f"{url_line}"
            f"---\n\n"
            f"# {item['title']}\n\n"
            f"**Source:** {item['author']}  \n"
            f"**Date:** {item['date']}\n\n"
            f"## Content\n\n"
            f"{item['body']}\n"
        )

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)

        written.append(filepath)

    print(f"Wrote {len(written)} content file(s).")
    return written
