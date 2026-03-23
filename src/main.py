"""CLI for KORODUR YouTube → Notion sync.

Usage:
    python -m src.main --scrape              # Extract YouTube metadata
    python -m src.main --categorize          # Categorize videos
    python -m src.main --create-db           # Create Notion database
    python -m src.main --sync --dry-run      # Preview Notion import
    python -m src.main --sync                # Import to Notion
    python -m src.main --all --dry-run       # Full pipeline (dry run)
"""

import argparse
import io
import json
import os
import sys

# Windows UTF-8 fix
if sys.platform == "win32" and not os.environ.get("PYTHONIOENCODING"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

from . import config
from .youtube_scraper import scrape_and_save, parse_video
from .categorizer import categorize_and_save
from .notion_db import get_client, create_database
from .notion_sync import sync_videos


def load_raw_videos() -> list[dict]:
    """Load and parse raw videos from disk."""
    with open(config.RAW_VIDEOS_PATH, "r", encoding="utf-8") as f:
        raw = json.load(f)
    videos = [parse_video(v) for v in raw]
    videos.sort(key=lambda v: v["upload_date"], reverse=True)
    return videos


def load_categorized_videos() -> list[dict]:
    """Load categorized videos from disk."""
    with open(config.CATEGORIZED_VIDEOS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def main():
    parser = argparse.ArgumentParser(description="KORODUR YouTube → Notion sync")
    parser.add_argument("--scrape", action="store_true", help="Scrape YouTube channel")
    parser.add_argument("--categorize", action="store_true", help="Categorize videos")
    parser.add_argument("--create-db", action="store_true", help="Create Notion database")
    parser.add_argument("--sync", action="store_true", help="Sync to Notion")
    parser.add_argument("--all", action="store_true", help="Run full pipeline")
    parser.add_argument("--dry-run", action="store_true", help="Preview without changes")

    args = parser.parse_args()

    if not any([args.scrape, args.categorize, args.create_db, args.sync, args.all]):
        parser.print_help()
        return

    if args.all or args.scrape:
        print("=" * 60)
        print("PHASE 1: Scraping YouTube channel")
        print("=" * 60)
        videos = scrape_and_save()
    else:
        videos = None

    if args.all or args.categorize:
        print("\n" + "=" * 60)
        print("PHASE 2: Categorizing videos")
        print("=" * 60)
        if videos is None:
            videos = load_raw_videos()
        categorized = categorize_and_save(videos)
    else:
        categorized = None

    if args.create_db:
        print("\n" + "=" * 60)
        print("PHASE 3: Creating Notion database")
        print("=" * 60)
        client = get_client()
        db_id = create_database(client)
        print(f"\nDatabase ID: {db_id}")
        print("Update YOUTUBE_DB_ID in .env before syncing.")
        return

    if args.all or args.sync:
        print("\n" + "=" * 60)
        print(f"PHASE 4: {'[DRY RUN] ' if args.dry_run else ''}Syncing to Notion")
        print("=" * 60)
        if categorized is None:
            categorized = load_categorized_videos()

        db_id = config.YOUTUBE_DB_ID
        if not db_id and not args.dry_run:
            print("ERROR: YOUTUBE_DB_ID not set in .env. Run --create-db first.")
            sys.exit(1)

        if args.dry_run:
            sync_videos(None, categorized, db_id or "dry-run", dry_run=True)
        else:
            client = get_client()
            sync_videos(client, categorized, db_id, dry_run=False)

    print("\nDone!")


if __name__ == "__main__":
    main()
