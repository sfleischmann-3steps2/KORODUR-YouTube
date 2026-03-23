"""Extract YouTube video metadata via yt-dlp."""

import json
import subprocess
import sys
from pathlib import Path

from . import config


def scrape_channel() -> list[dict]:
    """Run yt-dlp to extract full metadata for all videos on the channel."""
    print(f"Scraping {config.YOUTUBE_CHANNEL_URL} (full metadata, this may take a few minutes)...")

    result = subprocess.run(
        [
            sys.executable, "-m", "yt_dlp",
            "--dump-json",
            "--no-download",
            "--no-warnings",
            config.YOUTUBE_CHANNEL_URL,
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )

    if result.returncode != 0:
        raise RuntimeError(f"yt-dlp failed: {result.stderr}")

    videos = []
    for line in result.stdout.strip().split("\n"):
        if line.strip():
            videos.append(json.loads(line))

    print(f"Found {len(videos)} videos.")
    return videos


def parse_video(raw: dict) -> dict:
    """Extract relevant fields from raw yt-dlp JSON."""
    upload_date = raw.get("upload_date", "")
    if upload_date and len(upload_date) == 8:
        upload_date = f"{upload_date[:4]}-{upload_date[4:6]}-{upload_date[6:8]}"

    return {
        "id": raw.get("id", ""),
        "title": raw.get("title", raw.get("fulltitle", "")),
        "url": raw.get("webpage_url", raw.get("url", "")),
        "upload_date": upload_date,
        "duration": raw.get("duration", 0),
        "view_count": raw.get("view_count", 0),
        "description": raw.get("description", ""),
        "tags": raw.get("tags", []) or [],
        "thumbnail": raw.get("thumbnail", ""),
        "language": raw.get("language", ""),
    }


def scrape_and_save() -> list[dict]:
    """Scrape channel and save raw + parsed data."""
    Path(config.DATA_DIR).mkdir(parents=True, exist_ok=True)

    raw_videos = scrape_channel()

    # Save raw data
    with open(config.RAW_VIDEOS_PATH, "w", encoding="utf-8") as f:
        json.dump(raw_videos, f, ensure_ascii=False, indent=2)
    print(f"Raw data saved to {config.RAW_VIDEOS_PATH}")

    # Parse and return
    parsed = [parse_video(v) for v in raw_videos]
    parsed.sort(key=lambda v: v["upload_date"], reverse=True)

    print(f"\nVideos by year:")
    years: dict[str, int] = {}
    for v in parsed:
        year = v["upload_date"][:4] if v["upload_date"] else "unknown"
        years[year] = years.get(year, 0) + 1
    for year, count in sorted(years.items()):
        print(f"  {year}: {count}")

    return parsed
