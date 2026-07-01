"""Scrape a single JustDial listing page for phone/email."""

from scraper.plugins.justdial.engine import _dismiss_popups, _scrape_current_profile_page
from services.progress_service import interruptible_sleep


def scrape_justdial_page(driver, url: str) -> dict:
    result = {"phone": None, "email": None, "website": None, "name": None}
    if not url or "justdial.com" not in url.lower():
        return result
    try:
        driver.set_page_load_timeout(20)
        driver.get(url)
        interruptible_sleep(4)
        _dismiss_popups(driver)
        data = _scrape_current_profile_page(driver, url)
        phone = (data.get("phone") or "").strip()
        website = (data.get("website") or "").strip()
        if website and "justdial.com" in website.lower():
            website = ""
        result["phone"] = phone or None
        result["website"] = website or None
        result["name"] = (data.get("name") or "").strip() or None
    except Exception:
        pass
    return result
