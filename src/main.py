import sys
from pathlib import Path

# Ensure project root is on path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config_loader import load_config
from src.gmail_reader import fetch_newsletters
from src.youtube_fetcher import fetch_new_videos
from src.markdown_writer import write_content_files
from src.summarizer import summarize_and_cluster
from src.digest_builder import build_digest
from src.gmail_sender import send_digest


def run():
    print("ContentDigest — starting daily pipeline...")
    config = load_config()

    # 1. Collect content
    newsletters = fetch_newsletters(config)
    videos = fetch_new_videos(config)
    all_items = newsletters + videos

    if not all_items:
        print("No new content found. Skipping digest.")
        return

    # 2. Write individual markdown files
    write_content_files(all_items, config)

    # 3. Summarize and cluster
    clusters = summarize_and_cluster(all_items, config)

    # 4. Build digest
    digest_md = build_digest(clusters, len(all_items), config)

    # 5. Send email
    send_digest(digest_md, config)

    print(f"Done. {len(all_items)} item(s) processed.")


if __name__ == "__main__":
    run()
