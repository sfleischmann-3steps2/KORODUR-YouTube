"""Analyze and categorize YouTube videos based on title and description."""

import json
import re
from pathlib import Path

from . import config

# Known KORODUR product/brand names for matching
PRODUCT_KEYWORDS = {
    "KOROTOP": "KOROTOP",
    "KOROLIT": "KOROLIT",
    "KOROFLEX": "KOROFLEX",
    "KOROBON": "KOROBON",
    "KOROCOAT": "KOROCOAT",
    "KOROGARD": "KOROGARD",
    "KOROSIL": "KOROSIL",
    "KOROFILL": "KOROFILL",
    "KOROPOX": "KOROPOX",
    "KOROPUR": "KOROPUR",
    "MICROTOP": "MICROTOP",
    "KORITE": "KORITE",
    "KOROTAN": "KOROTAN",
    "KOROSEAL": "KOROSEAL",
    "KOROWELD": "KOROWELD",
    "KOROMINERAL": "KOROMINERAL",
    "NEODUR": "NEODUR",
    "RAPID SET": "Rapid Set",
    "RAPIDSET": "Rapid Set",
    "CEMENT ALL": "Rapid Set CEMENT ALL",
    "CONCRETE MIX": "Rapid Set Concrete Mix",
    "MORTAR MIX": "Rapid Set Mortar Mix",
    "TRU SELF": "TRU Self-Leveling",
    "TRU PC": "TRU PC",
    "CYBE": "CyBe",
    "GOODCAT": "Goodcat",
    "GRANIDUR": "Granidur",
    "FSCHEM": "FSCem",
    "FSCEM": "FSCem",
    "ASPHALT REPAIR": "Asphalt Repair Mix",
    "NEODUR LEVEL": "NEODUR Level",
    "NEODUR HE": "NEODUR HE",
}

# Manual overrides for videos that are hard to categorize automatically
TITLE_OVERRIDES = {
    "BAU 19": "Messe / Event",
    "BAU 19 ENG": "Messe / Event",
    "Concrete Roads": "Vorführung / Demo",
    "Goodcat Katzenstreu": "Produktvorstellung",
    "CYBE Models": "Produktvorstellung",
    "CyBe LASPHERE": "Produktvorstellung",
    "Silosystem": "Produktvorstellung",
    "Sanierungsprofil": "Produktvorstellung",
}

# Category detection rules (checked in order, first match wins)
CATEGORY_RULES = [
    {
        "category": "Schulung / Webinar",
        "patterns": [
            r"(?i)(schulung|training video|webinar|seminar|workshop|kurs|course)",
        ],
    },
    {
        "category": "Verarbeitung / Anleitung",
        "patterns": [
            r"(?i)(verarbeit|anleit|how.?to|tutorial|einbau|verlege|processing)",
            r"(?i)(schritt|step|instruction|guide|demonstration|fugensanierung)",
            r"(?i)(aufbring|imprägnierung|bodensanierung|parkdecksanierung)",
            r"(?i)(easy to use|misch|mixing)",
        ],
    },
    {
        "category": "Messe / Event",
        "patterns": [
            r"(?i)(messe|fair|exhibition|event|bau\s?\d{2,4}|bauma|domotex|digitalbau)",
            r"(?i)(concrete\s?roads.*20\d{2}|vorführung|pokaz)",
        ],
    },
    {
        "category": "Referenzprojekt",
        "patterns": [
            r"(?i)(referenz|references|objekt|baustelle|bauvorhaben)",
            r"(?i)(airport|flughafen|halle|warehouse|logistik|logistics|fabrik|factory|eishalle)",
            r"(?i)(gas\s?station|highway|time\s?lapse|rehabilitation|full depth|repair.*airport)",
            r"(?i)(jurawerkstätten|villingen|gdansk|arnhem|birmingham|atlanta|guernsey|haterd)",
            r"(?i)(vorfeld|stuttgart|hirschau|sydney)",
        ],
    },
    {
        "category": "Imagevideo",
        "patterns": [
            r"(?i)(image|unternehmen|company|portrait|firmen|about|wir sind|we are)",
            r"(?i)(jubiläum|anniversary|weltweit|worldwide|der begriff)",
            r"(?i)(rapidset\s?europe|preview)",
        ],
    },
    {
        "category": "Produktvorstellung",
        "patterns": [
            r"(?i)(produkt|product|neu|new|launch|vorstell|present|innovation)",
            r"(?i)(sichtestrich|selbstverlauf|self.?level|imagefilm)",
            r"(?i)(schnellestrich|cement\s?all|hocker)",
        ],
    },
]


def detect_language(video: dict) -> str:
    """Detect video language from title and description."""
    title = video["title"].lower()

    # Explicit language markers in title
    if " fr" in title or "(fr)" in title or "français" in title or "pokaz" in title.lower():
        if "pokaz" in title:
            return "PL"
        return "FR"
    if " eng" in title or "(en)" in title or " en " in title:
        return "EN"
    if "(deutsch)" in title or " de " in title:
        return "DE"

    text = f"{video['title']} {video['description']}".lower()

    fr_indicators = ["le ", "la ", "les ", "des ", "du ", "pour ", "avec ", "nous ", "notre "]
    en_indicators = ["the ", "and ", "for ", "with ", "our ", "this ", "that ", "from "]
    de_indicators = ["der ", "die ", "das ", "und ", "für ", "mit ", "bei ", "auf ", "aus "]

    fr_score = sum(1 for w in fr_indicators if w in text)
    en_score = sum(1 for w in en_indicators if w in text)
    de_score = sum(1 for w in de_indicators if w in text)

    if fr_score > en_score and fr_score > de_score:
        return "FR"
    if en_score > de_score:
        return "EN"
    return "DE"


def detect_category(video: dict) -> str:
    """Detect video category from title and description."""
    title = video["title"]

    # Check manual overrides first
    for keyword, category in TITLE_OVERRIDES.items():
        if keyword.lower() in title.lower():
            return category

    text = f"{title} {video['description']}"

    for rule in CATEGORY_RULES:
        for pattern in rule["patterns"]:
            if re.search(pattern, text):
                return rule["category"]

    return "Sonstiges"


def detect_products(video: dict) -> list[str]:
    """Find KORODUR product names mentioned in title/description."""
    text = f"{video['title']} {video['description']}".upper()
    found = []
    seen_names = set()
    for keyword, product in PRODUCT_KEYWORDS.items():
        if keyword.upper() in text and product not in seen_names:
            found.append(product)
            seen_names.add(product)
    return found


def categorize_videos(videos: list[dict]) -> list[dict]:
    """Add category, language, and product info to each video."""
    for video in videos:
        video["category"] = detect_category(video)
        video["detected_language"] = detect_language(video)
        video["detected_products"] = detect_products(video)

    return videos


def categorize_and_save(videos: list[dict]) -> list[dict]:
    """Categorize videos and save results."""
    Path(config.DATA_DIR).mkdir(parents=True, exist_ok=True)

    categorized = categorize_videos(videos)

    with open(config.CATEGORIZED_VIDEOS_PATH, "w", encoding="utf-8") as f:
        json.dump(categorized, f, ensure_ascii=False, indent=2)
    print(f"Categorized data saved to {config.CATEGORIZED_VIDEOS_PATH}")

    # Print summary
    categories: dict[str, int] = {}
    languages: dict[str, int] = {}
    for v in categorized:
        cat = v["category"]
        lang = v["detected_language"]
        categories[cat] = categories.get(cat, 0) + 1
        languages[lang] = languages.get(lang, 0) + 1

    print(f"\nKategorien-Verteilung ({len(categorized)} Videos):")
    for cat, count in sorted(categories.items(), key=lambda x: -x[1]):
        print(f"  {cat}: {count}")

    print(f"\nSprachen:")
    for lang, count in sorted(languages.items(), key=lambda x: -x[1]):
        print(f"  {lang}: {count}")

    products_found = sum(1 for v in categorized if v["detected_products"])
    print(f"\nVideos mit Produkt-Erkennung: {products_found}")

    return categorized
