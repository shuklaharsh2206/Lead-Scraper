"""Phase 5: discover and extract phone/email for a decision maker profile."""

import re

from urllib.parse import urlparse

from crawler.extractors import pick_best_email
from pipeline.google_search import (
    find_justdial_url_via_google,
    search_company_website,
    search_google_contacts,
)
from pipeline.justdial_contact import scrape_justdial_page
from pipeline.website_contact import scrape_website_contacts
from services.progress_service import interruptible_sleep


def _company_token(company: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (company or "").lower())[:12]


def _contact_matches_company(email: str | None, website: str | None, company: str) -> bool:
    token = _company_token(company)
    if not token or len(token) < 4:
        return True
    blob = f"{email or ''} {website or ''}".lower()
    return token in re.sub(r"[^a-z0-9]", "", blob)


def enrich_profile_contacts(
    driver,
    profile: dict,
    keyword: str,
    location: str,
) -> dict:
    """
    Try company website, Google snippet contacts, then JustDial listing.
    Returns {email, phone, website, source_tags}.
    """
    result: dict = {"email": None, "phone": None, "website": None, "source_tags": []}
    company = (profile.get("company") or "").strip()
    person_name = (profile.get("full_name") or "").strip()
    keyword = keyword.strip()
    location = location.strip()

    discovered = search_company_website(
        driver,
        company,
        location,
        person_name=person_name,
        keyword=keyword,
    )
    interruptible_sleep(2)

    if discovered and "justdial.com" in discovered.lower():
        jd = scrape_justdial_page(driver, discovered)
        if jd.get("phone"):
            result["phone"] = jd["phone"]
            result["source_tags"].append("justdial")
        if jd.get("website"):
            result["website"] = jd["website"]
    elif discovered:
        contacts = scrape_website_contacts(discovered)
        result["website"] = contacts.get("website") or discovered
        result["email"] = contacts.get("email")
        result["phone"] = contacts.get("phone")
        for tag in contacts.get("source_tags") or []:
            if tag not in result["source_tags"]:
                result["source_tags"].append(tag)
        if company and not _contact_matches_company(result["email"], result["website"], company):
            result["email"] = None
            result["phone"] = None
            result["website"] = None
            result["source_tags"] = [t for t in result["source_tags"] if t != "website"]

    if not result["email"] or not result["phone"]:
        g = search_google_contacts(
            driver,
            company,
            location,
            person_name=person_name,
            keyword=keyword,
        )
        if g.get("email") and not result["email"]:
            result["email"] = g["email"]
            if "google" not in result["source_tags"]:
                result["source_tags"].append("google")
        if g.get("phone") and not result["phone"]:
            result["phone"] = g["phone"]
            if "google" not in result["source_tags"]:
                result["source_tags"].append("google")

    if not result["email"] and not result["phone"]:
        jd_url = find_justdial_url_via_google(
            driver,
            company,
            location,
            person_name=person_name,
            keyword=keyword,
        )
        if jd_url:
            jd = scrape_justdial_page(driver, jd_url)
            if jd.get("phone"):
                result["phone"] = jd["phone"]
                result["source_tags"].append("justdial")
            if jd.get("website") and not result["website"]:
                result["website"] = jd["website"]

    if result["website"] and result["email"]:
        domain = urlparse(
            result["website"] if "://" in result["website"] else f"https://{result['website']}"
        ).netloc.lower().removeprefix("www.")
        result["email"] = pick_best_email([result["email"]], domain=domain) or result["email"]

    return result
