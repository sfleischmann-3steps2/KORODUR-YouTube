"""Sync categorized videos to Notion database."""

import os
import sys

from notion_client import Client

from . import config

# Windows UTF-8 fix
if sys.platform == "win32" and not os.environ.get("PYTHONIOENCODING"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


def _truncate(text: str, limit: int = 2000) -> str:
    if len(text) > limit:
        return text[: limit - 3] + "..."
    return text


def build_page_properties(video: dict) -> dict:
    """Build Notion page properties from a categorized video."""
    props: dict = {
        "Titel": {"title": [{"text": {"content": video["title"]}}]},
        "YouTube-URL": {"url": video["url"] or None},
        "YouTube-ID": {"rich_text": [{"text": {"content": video["id"]}}]},
        "Kategorie": {"select": {"name": video.get("category", "Sonstiges")}},
        "Sprache": {"select": {"name": video.get("detected_language", "DE")}},
        "Status": {"select": {"name": "Veröffentlicht"}},
    }

    if video.get("upload_date"):
        props["Upload-Datum"] = {"date": {"start": video["upload_date"]}}

    if video.get("duration"):
        props["Dauer (Sek.)"] = {"number": video["duration"]}

    if video.get("view_count"):
        props["Aufrufe"] = {"number": video["view_count"]}

    if video.get("description"):
        props["Beschreibung"] = {
            "rich_text": [{"text": {"content": _truncate(video["description"])}}]
        }

    if video.get("thumbnail"):
        props["Thumbnail"] = {"url": video["thumbnail"]}

    if video.get("tags"):
        props["Tags"] = {
            "multi_select": [{"name": tag[:100]} for tag in video["tags"][:10]]
        }

    return props


def sync_videos(
    client: Client, videos: list[dict], db_id: str, dry_run: bool = False
) -> None:
    """Create Notion pages for each video."""
    print(f"\n{'[DRY RUN] ' if dry_run else ''}Syncing {len(videos)} videos to Notion...")

    # Check for existing videos to avoid duplicates
    existing_ids = set()
    if not dry_run:
        existing_ids = _get_existing_video_ids(client, db_id)
        if existing_ids:
            print(f"Found {len(existing_ids)} existing videos in DB, skipping duplicates.")

    created = 0
    skipped = 0

    for i, video in enumerate(videos, 1):
        if video["id"] in existing_ids:
            print(f"  [{i}/{len(videos)}] SKIP (exists): {video['title']}")
            skipped += 1
            continue

        props = build_page_properties(video)

        if dry_run:
            cat = video.get("category", "?")
            lang = video.get("detected_language", "?")
            products = ", ".join(video.get("detected_products", [])) or "-"
            print(f"  [{i}/{len(videos)}] {video['title']}")
            print(f"           Kategorie: {cat} | Sprache: {lang} | Produkte: {products}")
        else:
            client.pages.create(
                parent={"database_id": db_id},
                properties=props,
            )
            print(f"  [{i}/{len(videos)}] Created: {video['title']}")
            created += 1

    print(f"\nDone. Created: {created}, Skipped: {skipped}")


def _get_existing_video_ids(client: Client, db_id: str) -> set[str]:
    """Query existing video IDs from the database."""
    ids = set()
    cursor = None
    while True:
        kwargs = {"database_id": db_id, "page_size": 100}
        if cursor:
            kwargs["start_cursor"] = cursor
        response = client.databases.query(**kwargs)
        for page in response.get("results", []):
            yt_id_prop = page.get("properties", {}).get("YouTube-ID", {})
            texts = yt_id_prop.get("rich_text", [])
            if texts:
                ids.add(texts[0].get("plain_text", ""))
        if not response.get("has_more"):
            break
        cursor = response.get("next_cursor")
    return ids
