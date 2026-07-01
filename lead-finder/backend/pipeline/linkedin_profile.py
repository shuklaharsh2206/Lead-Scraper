import json
import re

from selenium.webdriver.common.by import By

from pipeline.designations import is_decision_maker
from services.progress_service import interruptible_sleep

_LOGIN_MARKERS = (
    "authwall",
    "login",
    "signup",
    "join linkedin",
    "sign in",
    "checkpoint",
)


def _is_login_wall(driver) -> bool:
    url = (driver.current_url or "").lower()
    if any(m in url for m in ("authwall", "login", "checkpoint")):
        return True
    html = (driver.page_source or "").lower()
    if "join linkedin" in html and "sign in" in html:
        if len(html) < 50000:
            return True
    return False


def _parse_json_ld(html: str) -> dict:
    for match in re.finditer(
        r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
        html,
        re.S | re.I,
    ):
        try:
            data = json.loads(match.group(1))
            if isinstance(data, list):
                for item in data:
                    if isinstance(item, dict) and item.get("@type") in ("Person", "ProfilePage"):
                        return item
            elif isinstance(data, dict):
                return data
        except Exception:
            continue
    return {}


def _split_headline(headline: str) -> tuple[str, str]:
    if not headline:
        return "", ""
    for sep in (" at ", " @ ", " | ", " - "):
        if sep in headline:
            parts = headline.split(sep, 1)
            return parts[0].strip(), parts[1].strip()
    return headline.strip(), ""


def scrape_linkedin_profile(driver, url: str) -> dict | None:
    """Phase 2: scrape a public LinkedIn profile. Returns None if blocked or unusable."""
    try:
        driver.get(url)
        interruptible_sleep(4)
    except Exception:
        return None

    if _is_login_wall(driver):
        return None

    html = driver.page_source or ""
    if len(html) < 2000:
        return None

    profile: dict = {
        "linkedin_url": url.split("?")[0].rstrip("/"),
        "full_name": "",
        "designation": "",
        "company": "",
        "location": "",
        "headline": "",
        "about": "",
    }

    jld = _parse_json_ld(html)
    if jld:
        profile["full_name"] = (jld.get("name") or "").strip()
        profile["headline"] = (jld.get("jobTitle") or jld.get("description") or "").strip()
        works = jld.get("worksFor") or {}
        if isinstance(works, dict):
            profile["company"] = (works.get("name") or "").strip()
        addr = jld.get("address") or {}
        if isinstance(addr, dict):
            locality = addr.get("addressLocality") or ""
            region = addr.get("addressRegion") or ""
            country = addr.get("addressCountry") or ""
            profile["location"] = ", ".join(p for p in [locality, region, country] if p)

    for sel in (
        "h1.text-heading-xlarge",
        "h1.top-card-layout__title",
        "h1",
    ):
        try:
            el = driver.find_element(By.CSS_SELECTOR, sel)
            name = (el.text or "").strip()
            if name and len(name) > 1:
                profile["full_name"] = name
                break
        except Exception:
            continue

    if not profile["full_name"]:
        title = driver.title or ""
        if "|" in title:
            profile["full_name"] = title.split("|")[0].strip()

    for sel in (
        "div.text-body-medium",
        "div.top-card-layout__headline",
        ".top-card__subline-item",
    ):
        try:
            el = driver.find_element(By.CSS_SELECTOR, sel)
            headline = (el.text or "").strip()
            if headline:
                profile["headline"] = headline
                break
        except Exception:
            continue

    if not profile["headline"]:
        try:
            meta = driver.find_element(By.XPATH, "//meta[@property='og:description']")
            profile["headline"] = (meta.get_attribute("content") or "").strip()
        except Exception:
            pass

    designation, company = _split_headline(profile["headline"])
    if designation:
        profile["designation"] = designation
    if company and not profile["company"]:
        profile["company"] = company

    if not profile["location"]:
        for el in driver.find_elements(By.CSS_SELECTOR, "span.text-body-small"):
            text = (el.text or "").strip()
            if text and "," in text and len(text) < 80:
                profile["location"] = text
                break

    if not profile["full_name"]:
        return None

    if not is_decision_maker(profile["designation"], profile["headline"]):
        return None

    return profile
