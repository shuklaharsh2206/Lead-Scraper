import re
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from crawler.extractors import (
    domain_from_url,
    extract_emails,
    extract_json_ld_contacts,
    extract_phones,
    pick_best_email,
)
from scraper.browser import chrome_session
from services.progress_service import interruptible_sleep

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)

CONTACT_PATHS = ("/contact", "/contact-us", "/contactus", "/get-in-touch", "/about", "/about-us", "/team")


def _pick_best_phone(phones: list[str]) -> str | None:
    for p in phones:
        digits = re.sub(r"\D", "", p or "")
        if len(digits) >= 10:
            if digits.startswith("91") and len(digits) >= 12:
                digits = digits[-10:]
            if len(digits) == 10 and digits[0] in "6789":
                return digits
    return None


def _fetch(session: requests.Session, url: str, timeout: int = 12) -> str | None:
    try:
        resp = session.get(url, timeout=timeout, allow_redirects=True)
        if resp.status_code >= 400:
            return None
        ctype = resp.headers.get("content-type", "")
        if "text/html" not in ctype and "application/xhtml" not in ctype:
            return None
        return resp.text
    except requests.RequestException:
        return None


def _parse_html_contacts(html: str) -> tuple[list[str], list[str]]:
    soup = BeautifulSoup(html, "html.parser")
    script_blob = " ".join(tag.string for tag in soup.find_all("script") if tag.string)
    ld_emails, ld_phones, _ = extract_json_ld_contacts(html)
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    text = soup.get_text(" ", strip=True)
    hrefs = " ".join(a.get("href", "") for a in soup.find_all("a", href=True))
    blob = f"{text} {hrefs} {script_blob}"
    emails = extract_emails(blob) + ld_emails
    phones = extract_phones(blob) + ld_phones
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if href.startswith("mailto:"):
            emails.extend(extract_emails(href.replace("mailto:", "")))
        if href.startswith("tel:"):
            phones.extend(extract_phones(href.replace("tel:", "")))
    return list(dict.fromkeys(emails)), list(dict.fromkeys(phones))


def _fetch_rendered(session: requests.Session, url: str) -> tuple[list[str], list[str]]:
    """Chrome fallback for JS-rendered contact footers."""
    emails: list[str] = []
    phones: list[str] = []
    try:
        with chrome_session(interactive=True) as driver:
            driver.set_page_load_timeout(15)
            driver.get(url)
            interruptible_sleep(3)
            emails, phones = _parse_html_contacts(driver.page_source or "")
    except Exception:
        pass
    return emails, phones


def scrape_website_contacts(website_url: str) -> dict:
    """Phase 5: scrape contact/about pages for email and phone."""
    result = {"email": None, "phone": None, "website": website_url, "source_tags": []}
    if not website_url:
        return result

    if not website_url.startswith("http"):
        website_url = f"https://{website_url}"

    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})

    parsed = urlparse(website_url)
    base = f"{parsed.scheme}://{parsed.netloc}"
    domain = domain_from_url(base)

    all_emails: list[str] = []
    all_phones: list[str] = []
    urls_to_try = [base]
    for path in CONTACT_PATHS:
        urls_to_try.append(urljoin(base, path))

    seen_pages: set[str] = set()
    for url in urls_to_try:
        norm = url.rstrip("/")
        if norm in seen_pages:
            continue
        seen_pages.add(norm)
        html = _fetch(session, url)
        if not html:
            continue
        page_emails, page_phones = _parse_html_contacts(html)
        all_emails.extend(page_emails)
        all_phones.extend(page_phones)

    if not all_emails:
        rendered_emails, rendered_phones = _fetch_rendered(session, base)
        all_emails.extend(rendered_emails)
        all_phones.extend(rendered_phones)

    domain_emails = [e for e in dict.fromkeys(all_emails) if domain and domain in e]
    email = pick_best_email(domain_emails, domain=domain) or pick_best_email(
        list(dict.fromkeys(all_emails)), domain=domain
    )
    phone = _pick_best_phone(list(dict.fromkeys(all_phones)))

    if email:
        result["email"] = email
        result["source_tags"].append("website")
    if phone:
        result["phone"] = phone
        if "website" not in result["source_tags"]:
            result["source_tags"].append("website")

    result["website"] = base
    return result
