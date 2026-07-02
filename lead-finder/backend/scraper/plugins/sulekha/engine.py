import re

from selenium.common.exceptions import StaleElementReferenceException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from scraper.base import BaseScraperEngine, LeadResult
from scraper.browser import chrome_session
from services.data_processor import has_phone_number, is_business_website
from services.progress_service import JobCancelled, abort_if_cancelled, interruptible_sleep

_PHONE_RE = re.compile(
    r"\+91[-\s]?[0-9]{10}|(?<!\d)0?[6-9]\d{9}(?!\d)"
)


def _slug(text: str) -> str:
    return text.strip().lower().replace(" ", "-")


def _keyword_variants(keyword: str) -> list[str]:
    """Build Sulekha category slug candidates (e.g. plumber -> plumbers, interior designer -> home-interior-designers)."""
    base = _slug(keyword)
    out: list[str] = []

    def add(value: str) -> None:
        if value and value not in out:
            out.append(value)

    add(base)
    if not base.endswith("s"):
        add(f"{base}s")
    for prefix in ("home-", "local-"):
        add(f"{prefix}{base}")
        if not base.endswith("s"):
            add(f"{prefix}{base}s")
    words = base.split("-")
    if len(words) > 1:
        last = words[-1]
        if not last.endswith("s"):
            add("-".join(words[:-1] + [f"{last}s"]))
    return out


def _normalize_phone(raw: str | None) -> str | None:
    if not raw:
        return None
    digits = re.sub(r"\D", "", raw)
    if digits.startswith("91") and len(digits) >= 12:
        digits = digits[-10:]
    if len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    if len(digits) == 10 and digits[0] in "6789":
        return digits
    cleaned = raw.strip()
    return cleaned or None


def _phone_from_text(text: str) -> str | None:
    for match in _PHONE_RE.findall(text or ""):
        phone = _normalize_phone(match)
        if phone:
            return phone
    return None


def _extract_phone_from_element(element) -> str | None:
    for tel in element.find_elements(By.XPATH, ".//a[starts-with(@href,'tel:')]"):
        phone = _normalize_phone((tel.get_attribute("href") or "").replace("tel:", ""))
        if phone:
            return phone
    return _phone_from_text(element.text)


def _extract_phone_from_page(driver) -> str | None:
    for tel in driver.find_elements(By.XPATH, "//a[starts-with(@href,'tel:')]"):
        phone = _normalize_phone((tel.get_attribute("href") or "").replace("tel:", ""))
        if phone:
            return phone

    for anchor in driver.find_elements(
        By.XPATH,
        "//a[contains(@href,'whatsapp') or contains(@href,'wa.me')]",
    ):
        href = anchor.get_attribute("href") or ""
        match = re.search(r"(?:wa\.me/|phone=)(\d{10,12})", href)
        if match:
            phone = _normalize_phone(match.group(1))
            if phone:
                return phone

    return _phone_from_text(driver.page_source)


def _domain_from_url(url: str) -> str | None:
    try:
        return (
            url.replace("https://", "")
            .replace("http://", "")
            .replace("www.", "")
            .split("/")[0]
        )
    except Exception:
        return None


def _listing_has_results(driver) -> bool:
    if driver.find_elements(By.XPATH, "//a[contains(@href,'/profile/')]"):
        return True
    if driver.find_elements(By.XPATH, "//h3"):
        return True
    return False


def _resolve_listing_url(driver, keyword: str, location: str) -> str | None:
    """Find a Sulekha category listing URL that actually has business cards."""
    loc_slug = _slug(location)
    loc_variants = [loc_slug]
    if "-" in loc_slug:
        loc_variants.append(loc_slug.split("-")[0])

    tried: set[str] = set()
    for kw_slug in _keyword_variants(keyword):
        for loc in dict.fromkeys(loc_variants):
            url = f"https://www.sulekha.com/{kw_slug}/{loc}"
            if url in tried:
                continue
            tried.add(url)
            try:
                driver.get(url)
                interruptible_sleep(3)
                try:
                    WebDriverWait(driver, 12).until(
                        EC.presence_of_element_located(
                            (By.XPATH, "//a[contains(@href,'/profile/')] | //h3")
                        )
                    )
                except Exception:
                    pass
                if _listing_has_results(driver):
                    print(f"Sulekha: using listing {url}")
                    return url
            except Exception as exc:
                print(f"Sulekha: listing probe failed for {url}: {exc}")
    return None


def _card_root(element):
    for xpath in (
        "./ancestor::article[1]",
        "./ancestor::div[contains(@class,'rounded')][1]",
        "./ancestor::div[contains(@class,'bg-white')][1]",
    ):
        try:
            return element.find_element(By.XPATH, xpath)
        except Exception:
            continue
    return element


def _parse_cards(driver, keyword: str, location: str) -> list[LeadResult]:
    """Extract leads from listing cards via profile links and nearby headings."""
    results: list[LeadResult] = []
    seen_profiles: set[str] = set()

    profile_links = driver.find_elements(By.XPATH, "//a[contains(@href,'/profile/')]")
    for link in profile_links:
        try:
            href = (link.get_attribute("href") or "").split("?")[0].rstrip("/")
            if not href or href in seen_profiles:
                continue
            seen_profiles.add(href)

            card = _card_root(link)
            name = ""
            for h3 in card.find_elements(By.XPATH, ".//h3"):
                name = (h3.text or "").strip()
                if name:
                    break
            if not name:
                name = (link.text or "").strip()
            if not name or len(name) < 2:
                continue

            phone = _extract_phone_from_element(card)
            address = ""
            for addr in card.find_elements(By.XPATH, ".//address"):
                address = (addr.text or "").strip()
                if address:
                    break

            rating = None
            for rat_el in card.find_elements(
                By.XPATH,
                ".//span[contains(@class,'font-bold')]",
            ):
                try:
                    val = float((rat_el.text or "").strip())
                    if 0 < val <= 5:
                        rating = val
                        break
                except ValueError:
                    continue

            review_count = None
            for rev_el in card.find_elements(By.XPATH, ".//a[contains(@href,'/reviews')]"):
                match = re.search(r"(\d+)", rev_el.text or "")
                if match:
                    review_count = int(match.group(1))
                    break

            profile_url = href if href.startswith("http") else f"https://www.sulekha.com{href}"

            results.append(
                LeadResult(
                    name=name,
                    address=address,
                    phone_number=phone,
                    website=None,
                    domain=None,
                    category=keyword,
                    location=location,
                    reviews_count=review_count,
                    reviews_average=rating,
                    latitude=None,
                    longitude=None,
                    source="Sulekha",
                    source_url=profile_url,
                )
            )
        except StaleElementReferenceException:
            continue
        except Exception as exc:
            print(f"Sulekha card error: {exc}")

    return results


def _enrich_from_profile(driver, lead: LeadResult, return_url: str) -> LeadResult:
    """Open profile page when the listing card did not expose a phone number."""
    if not lead.source_url or has_phone_number(lead):
        return lead

    try:
        driver.get(lead.source_url)
        interruptible_sleep(3)

        phone = _extract_phone_from_page(driver)
        if phone:
            lead.phone_number = phone

        if not has_phone_number(lead):
            for anchor in driver.find_elements(By.XPATH, "//a[starts-with(@href,'http')]"):
                href = anchor.get_attribute("href") or ""
                if is_business_website(href):
                    lead.website = href
                    lead.domain = _domain_from_url(href)
                    break
    except JobCancelled:
        raise
    except Exception as exc:
        print(f"Sulekha profile enrich error: {exc}")
    finally:
        try:
            driver.get(return_url)
            interruptible_sleep(2)
        except Exception:
            pass

    return lead


class SulekhaEngine(BaseScraperEngine):
    SOURCE_ID = "sulekha"
    DISPLAY_NAME = "Sulekha"

    def validate_inputs(self, keyword: str, location: str) -> tuple[bool, str]:
        if not keyword or not keyword.strip():
            return False, "Keyword cannot be empty."
        if not location or not location.strip():
            return False, "Location cannot be empty."
        return True, ""

    def run(
        self,
        keyword: str,
        location: str,
        total: int,
        progress_callback: callable,
        lead_callback: callable = None,
        radius: str | None = None,
        lat: float | None = None,
        lng: float | None = None,
    ) -> list[LeadResult]:
        keyword = keyword.strip()
        location = location.strip()

        progress_callback(10, "Initializing search", 0)
        results: list[LeadResult] = []
        seen: set[tuple[str, str]] = set()

        with chrome_session(interactive=True) as driver:
            progress_callback(20, "Opening Sulekha", 0)
            listing_url = _resolve_listing_url(driver, keyword, location)
            if not listing_url:
                progress_callback(
                    100,
                    "No Sulekha listings found. Try a broader keyword or location.",
                    0,
                )
                return []

            page_num = 1
            while len(results) < total:
                abort_if_cancelled()
                url = listing_url if page_num == 1 else f"{listing_url}/page-{page_num}"
                if page_num > 1:
                    driver.get(url)
                    interruptible_sleep(3)

                progress_callback(35, "Finding businesses", len(results))
                page_leads = _parse_cards(driver, keyword, location)
                if not page_leads:
                    print(f"Sulekha: no cards on {url}")
                    break

                added = 0
                for lead in page_leads:
                    if len(results) >= total:
                        break

                    lead = _enrich_from_profile(driver, lead, url)
                    if not has_phone_number(lead):
                        continue

                    key = ((lead.name or "").lower(), (lead.phone_number or "").strip())
                    if key in seen:
                        continue
                    seen.add(key)
                    results.append(lead)
                    added += 1
                    if lead_callback:
                        lead_callback(lead)

                    progress_callback(
                        45 + int(min(len(results) / max(total, 1), 1) * 40),
                        f"Extracting contact data ({len(results)}/{total})",
                        len(results),
                    )

                if len(results) >= total:
                    break
                if added == 0 and page_num > 1:
                    break

                page_num += 1
                if page_num > 15:
                    break

            progress_callback(90, "Finalizing results", len(results))

        progress_callback(100, "Completed", len(results))
        return results
