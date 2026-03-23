"""Configuration for KORODUR YouTube → Notion sync."""

import os
from dotenv import load_dotenv

load_dotenv()

NOTION_TOKEN = os.getenv("NOTION_TOKEN", "")
NOTION_PARENT_PAGE_ID = os.getenv("NOTION_PARENT_PAGE_ID", "")

# Existing Produktdatenbank for Relation property
PRODUKT_DB_ID = "2ec670e1-9e1a-81b2-a88c-db34ba585df6"

# Will be set after DB creation
YOUTUBE_DB_ID = os.getenv("YOUTUBE_DB_ID", "")

YOUTUBE_CHANNEL_URL = "https://www.youtube.com/@KORODUR/videos"

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
RAW_VIDEOS_PATH = os.path.join(DATA_DIR, "raw_videos.json")
CATEGORIZED_VIDEOS_PATH = os.path.join(DATA_DIR, "videos_categorized.json")
