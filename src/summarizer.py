import json

import anthropic


MAX_BODY_CHARS = 80_000


def _get_client() -> anthropic.Anthropic:
    return anthropic.Anthropic()


def _summarize_item(client: anthropic.Anthropic, item: dict, config: dict) -> str:
    """Generate a bullet-point summary for a single content item."""
    model = config["anthropic"]["model"]
    persona = config["persona"]
    interests = ", ".join(persona["interests"])
    body = item["body"][:MAX_BODY_CHARS]

    prompt = (
        f"You are summarizing content for a {persona['role']}.\n\n"
        f"Summarize the following {item['source']} content in 3-5 bullet points.\n"
        f"Focus on: key claims, novel insights, practical implications for {interests}.\n\n"
        f"Title: {item['title']}\n"
        f"Author: {item['author']}\n\n"
        f"Content:\n{body}"
    )

    response = client.messages.create(
        model=model,
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text


def _cluster_summaries(client: anthropic.Anthropic, items_with_summaries: list[dict],
                       config: dict) -> dict:
    """Cluster all summaries into Novel / Contrarian / Matters sections."""
    model = config["anthropic"]["model"]
    persona = config["persona"]
    interests = ", ".join(persona["interests"])

    summaries_data = []
    for item in items_with_summaries:
        entry = {
            "title": item["title"],
            "author": item["author"],
            "source": item["source"],
            "summary": item["summary"],
        }
        if item.get("url"):
            entry["url"] = item["url"]
        summaries_data.append(entry)

    prompt = (
        f"You are creating a daily content digest for a {persona['role']} "
        f"interested in {interests}.\n\n"
        f"Below are summaries of today's content. Cluster them into exactly three sections:\n\n"
        f"1. **What's Novel** — Genuinely new ideas, announcements, or capabilities "
        f"that the reader likely hasn't seen before.\n"
        f"2. **What's Contrarian** — Takes that challenge conventional wisdom, go against "
        f"the mainstream narrative, or present a surprising perspective.\n"
        f"3. **Why It Matters to Me** — Practical implications, action items, or strategic "
        f"considerations specifically relevant to a {persona['role']}.\n\n"
        f"Rules:\n"
        f"- Each item should appear in exactly one section (the best fit).\n"
        f"- For each item, write a 2-3 sentence entry referencing the source title and author.\n"
        f"- If a section has no items, write \"Nothing stood out today.\"\n"
        f"- Use markdown formatting.\n\n"
        f"Content summaries:\n{json.dumps(summaries_data, indent=2)}"
    )

    response = client.messages.create(
        model=model,
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}],
    )

    return {"clustered_digest": response.content[0].text}


def summarize_and_cluster(items: list[dict], config: dict) -> dict:
    """Two-stage pipeline: summarize each item, then cluster all summaries."""
    client = _get_client()

    # Stage 1: Individual summaries
    print(f"Summarizing {len(items)} item(s)...")
    for item in items:
        item["summary"] = _summarize_item(client, item, config)

    # Stage 2: Clustering
    print("Clustering summaries...")
    result = _cluster_summaries(client, items, config)

    return result
