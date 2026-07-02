from typing import Optional

# Different scraper versions have stored the same source under different
# casing over time (e.g. "justdial" vs "JustDial"). Normalize for display
# and filtering so the database doesn't need a data migration.
SOURCE_DISPLAY_NAMES = {
    "google_maps": "Google Maps",
    "google maps": "Google Maps",
    "justdial": "JustDial",
    "indiamart": "IndiaMART",
    "sulekha": "Sulekha",
}


def canonical_source(raw: Optional[str]) -> Optional[str]:
    if not raw:
        return raw
    return SOURCE_DISPLAY_NAMES.get(raw.strip().lower(), raw.strip())
