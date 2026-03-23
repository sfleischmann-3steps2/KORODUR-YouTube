"""Create and manage the YouTube Notion database."""

from notion_client import Client

from . import config


def get_client() -> Client:
    if not config.NOTION_TOKEN:
        raise ValueError("NOTION_TOKEN not set in .env")
    return Client(auth=config.NOTION_TOKEN)


def create_database(client: Client) -> str:
    """Create the YouTube video database in Notion."""
    if not config.NOTION_PARENT_PAGE_ID:
        raise ValueError("NOTION_PARENT_PAGE_ID not set in .env")

    properties = {
        "Titel": {"title": {}},
        "YouTube-URL": {"url": {}},
        "Upload-Datum": {"date": {}},
        "Dauer (Sek.)": {"number": {"format": "number"}},
        "Aufrufe": {"number": {"format": "number_with_commas"}},
        "Kategorie": {
            "select": {
                "options": [
                    {"name": "Produktvorstellung", "color": "blue"},
                    {"name": "Referenzprojekt", "color": "green"},
                    {"name": "Verarbeitung / Anleitung", "color": "orange"},
                    {"name": "Messe / Event", "color": "purple"},
                    {"name": "Imagevideo", "color": "pink"},
                    {"name": "Schulung / Webinar", "color": "yellow"},
                    {"name": "Prüfung / Test", "color": "gray"},
                    {"name": "Vorführung / Demo", "color": "brown"},
                    {"name": "Sonstiges", "color": "default"},
                ]
            }
        },
        "Sprache": {
            "select": {
                "options": [
                    {"name": "DE", "color": "red"},
                    {"name": "EN", "color": "blue"},
                    {"name": "FR", "color": "green"},
                    {"name": "PL", "color": "orange"},
                ]
            }
        },
        "Beschreibung": {"rich_text": {}},
        "Tags": {"multi_select": {"options": []}},
        "Thumbnail": {"url": {}},
        "YouTube-ID": {"rich_text": {}},
        "Produkte": {
            "relation": {
                "database_id": config.PRODUKT_DB_ID,
                "single_property": {},
            }
        },
        "Status": {
            "select": {
                "options": [
                    {"name": "Veröffentlicht", "color": "green"},
                    {"name": "Entwurf", "color": "yellow"},
                    {"name": "Archiviert", "color": "gray"},
                ]
            }
        },
    }

    response = client.databases.create(
        parent={"type": "page_id", "page_id": config.NOTION_PARENT_PAGE_ID},
        title=[{"type": "text", "text": {"content": "YouTube Videos"}}],
        icon={"type": "emoji", "emoji": "🎬"},
        properties=properties,
    )

    db_id = response["id"]
    print(f"Database created: {db_id}")
    print(f"Add this to your .env: YOUTUBE_DB_ID={db_id}")
    return db_id
