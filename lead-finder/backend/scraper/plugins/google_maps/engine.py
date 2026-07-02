import math
import re
import urllib.parse

import requests
from selenium.common.exceptions import (
    StaleElementReferenceException,
    TimeoutException,
    WebDriverException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from scraper.base import BaseScraperEngine, LeadResult
from scraper.plugins.google_maps.models import Business, BusinessList
from scraper.browser import chrome_session
from services.progress_service import JobCancelled, abort_if_cancelled, interruptible_sleep

LISTING_SELECTOR = 'div[role="feed"] a[href*="/maps/place/"]'
LISTING_SELECTOR_FALLBACK = 'a[href*="/maps/place/"]'
FEED_SELECTOR = 'div[role="feed"]'
NAME_SELECTORS = ('h1.DUwDvf', 'h1.fontHeadlineLarge', 'h1[class*="fontHeadline"]')
ADDRESS_SELECTOR = 'button[data-item-id="address"]'
WEBSITE_SELECTOR = 'a[data-item-id="authority"]'
PHONE_SELECTOR = 'button[data-item-id^="phone:tel:"]'
REVIEW_COUNT_SELECTOR = 'div[jsaction*="pane.reviewChart.moreReviews"] span'
REVIEW_RATING_SELECTOR = 'div[jsaction*="pane.reviewChart.moreReviews"] div[role="img"]'

PLACE_WAIT_SEC = 6
PAGE_LOAD_PAUSE = 1.2


def extract_coordinates_from_url(url: str) -> tuple[float | None, float | None]:
    try:
        if '/@' not in url:
            return None, None
        coordinates = url.split('/@')[1].split('/')[0]
        parts = coordinates.split(',')
        if len(parts) < 2:
            return None, None
        lat = float(parts[0])
        lng = float(parts[1])
        if not (-90 <= lat <= 90) or not (-180 <= lng <= 180):
            return None, None
        return lat, lng
    except Exception:
        return None, None


def place_key_from_url(url: str) -> str:
    if not url:
        return ""
    match = re.search(r'/place/([^/?#]+)', url)
    if match:
        return urllib.parse.unquote(match.group(1)).lower()
    return url.split("?")[0].lower()


def parse_radius_km(radius: str | None) -> float | None:
    if not radius:
        return None
    match = re.match(r'(\d+(?:\.\d+)?)\s*km', radius.strip().lower())
    return float(match.group(1)) if match else None


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    )
    return 2 * r * math.asin(math.sqrt(a))


def geocode_location(location: str) -> tuple[float | None, float | None]:
    try:
        response = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": location, "format": "json", "limit": 1},
            headers={"User-Agent": "LeadFinder/1.0"},
            timeout=10,
        )
        response.raise_for_status()
        data = response.json()
        if data:
            return float(data[0]["lat"]), float(data[0]["lon"])
    except Exception:
        pass
    return None, None


def _dismiss_consent(driver) -> None:
    for text in ("Accept all", "Reject all", "I agree"):
        try:
            buttons = driver.find_elements(
                By.XPATH, f'//button[contains(., "{text}")]'
            )
            if buttons:
                buttons[0].click()
                interruptible_sleep(1)
                return
        except Exception:
            pass


def _scroll_feed(driver, passes: int = 3) -> bool:
    """Scroll the results panel; returns True if new content likely loaded."""
    grew = False
    for _ in range(passes):
        try:
            feed = driver.find_element(By.CSS_SELECTOR, FEED_SELECTOR)
            prev_height = driver.execute_script("return arguments[0].scrollHeight", feed)
            driver.execute_script(
                "arguments[0].scrollTop = arguments[0].scrollHeight", feed
            )
            interruptible_sleep(1.5)
            new_height = driver.execute_script("return arguments[0].scrollHeight", feed)
            if new_height > prev_height:
                grew = True
        except Exception:
            driver.execute_script("window.scrollBy(0, 1500);")
            interruptible_sleep(1)
    return grew


def _go_to_results(driver, search_results_url: str) -> None:
    if "/search/" in driver.current_url:
        return
    driver.get(search_results_url)
    interruptible_sleep(1.5)
    try:
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, LISTING_SELECTOR_FALLBACK))
        )
    except TimeoutException:
        pass


def _unique_place_links(driver) -> list[tuple[str, str]]:
    """Return deduped (place_url, aria_label) pairs from the results feed."""
    seen: set[str] = set()
    results: list[tuple[str, str]] = []
    elements = driver.find_elements(By.CSS_SELECTOR, LISTING_SELECTOR)
    if not elements:
        elements = driver.find_elements(By.CSS_SELECTOR, LISTING_SELECTOR_FALLBACK)
    for el in elements:
        try:
            href = (el.get_attribute("href") or "").strip()
            if "/place/" not in href:
                continue
            key = place_key_from_url(href)
            if not key or key in seen:
                continue
            seen.add(key)
            label = (el.get_attribute("aria-label") or "").strip()
            clean_url = href.split("?")[0]
            results.append((clean_url, label))
        except StaleElementReferenceException:
            continue
    return results


def _text_from_selectors(driver, selectors: tuple[str, ...]) -> str:
    for selector in selectors:
        try:
            elements = driver.find_elements(By.CSS_SELECTOR, selector)
            if elements and elements[0].text.strip():
                return elements[0].text.strip()
        except Exception:
            continue
    return ""


def _text_from_selector(driver, selector: str) -> str:
    try:
        elements = driver.find_elements(By.CSS_SELECTOR, selector)
        if elements:
            return elements[0].text.strip()
    except Exception:
        pass
    return ""


def _href_from_selector(driver, selector: str) -> str:
    try:
        elements = driver.find_elements(By.CSS_SELECTOR, selector)
        if elements:
            return (elements[0].get_attribute("href") or "").strip()
    except Exception:
        pass
    return ""


def _parse_reviews(driver) -> tuple[int | None, float | None]:
    count = None
    average = None
    try:
        count_el = driver.find_elements(By.CSS_SELECTOR, REVIEW_COUNT_SELECTOR)
        if count_el:
            count_text = count_el[0].text.split()[0].replace(",", "").strip()
            if count_text.isdigit():
                count = int(count_text)
    except Exception:
        pass
    try:
        rating_el = driver.find_elements(By.CSS_SELECTOR, REVIEW_RATING_SELECTOR)
        if rating_el:
            label = rating_el[0].get_attribute("aria-label") or ""
            match = re.search(r"([\d.,]+)", label)
            if match:
                average = float(match.group(1).replace(",", "."))
    except Exception:
        pass
    return count, average


def _wait_for_place_name(driver, wait: WebDriverWait, previous_name: str = "") -> str:
    def loaded(d):
        name = _text_from_selectors(d, NAME_SELECTORS)
        return bool(name) and name != previous_name

    try:
        wait.until(loaded)
    except TimeoutException:
        pass
    return _text_from_selectors(driver, NAME_SELECTORS)


def _progress_pct(found: int, total: int, stage: int) -> int:
    """stage 0=init, 1=scanning, 2=extracting, 3=done"""
    if stage <= 1:
        return 10 + stage * 15
    if total <= 0:
        return 90
    ratio = min(found / total, 1.0)
    return 40 + int(ratio * 50)


class GoogleMapsEngine(BaseScraperEngine):
    SOURCE_ID = "google_maps"
    DISPLAY_NAME = "Google Maps"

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
        has_coords = lat is not None and lng is not None
        search_for = f"{keyword.strip()} in {location.strip()}"
        radius_km = parse_radius_km(radius)
        # With radius, many listings are skipped — scan more before stopping.
        if radius_km:
            max_attempts = max(total * 15, 100)
            max_scrolls = 35
        else:
            max_attempts = max(total * 6, 40)
            max_scrolls = 20

        progress_callback(10, "Initializing search", 0)

        try:
            with chrome_session() as driver:
                wait = WebDriverWait(driver, PLACE_WAIT_SEC)

                if has_coords:
                    # Precise coordinates (e.g. "near me") — center the search directly
                    # instead of relying on Maps' own text geocoding.
                    search_url = (
                        "https://www.google.com/maps/search/"
                        + urllib.parse.quote(keyword.strip())
                        + f"/@{lat},{lng},14z"
                    )
                else:
                    search_url = (
                        "https://www.google.com/maps/search/"
                        + urllib.parse.quote(search_for)
                    )
                driver.get(search_url)
                interruptible_sleep(2.5)
                _dismiss_consent(driver)

                try:
                    WebDriverWait(driver, 20).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, LISTING_SELECTOR))
                    )
                except TimeoutException:
                    progress_callback(
                        100,
                        "No Google Maps listings found. Try a broader keyword or location.",
                        0,
                    )
                    return []

                if has_coords:
                    center_lat, center_lng = lat, lng
                else:
                    center_lat, center_lng = extract_coordinates_from_url(driver.current_url)
                    if center_lat is None:
                        center_lat, center_lng = geocode_location(location.strip())

                progress_callback(25, "Finding businesses", 0)

                business_list = BusinessList()
                visited_places: set[str] = set()
                opened_count = 0
                skipped_radius = 0
                skipped_no_phone = 0
                no_new_scrolls = 0
                previous_name = ""
                search_results_url = driver.current_url
                qualified_count = 0

                while qualified_count < total and no_new_scrolls < max_scrolls:
                    abort_if_cancelled()
                    if opened_count >= max_attempts:
                        break

                    _go_to_results(driver, search_results_url)
                    place_links = _unique_place_links(driver)
                    new_places = [
                        (url, label) for url, label in place_links
                        if place_key_from_url(url) not in visited_places
                    ]

                    if not new_places:
                        no_new_scrolls += 1
                        grew = _scroll_feed(driver)
                        if not grew:
                            interruptible_sleep(1)
                        continue

                    no_new_scrolls = 0

                    for place_url, _label in new_places:
                        if qualified_count >= total or opened_count >= max_attempts:
                            break

                        key = place_key_from_url(place_url)
                        if key in visited_places:
                            continue
                        visited_places.add(key)

                        try:
                            lat, lng = extract_coordinates_from_url(place_url)
                            if radius_km and center_lat is not None and lat is not None and lng is not None:
                                if haversine_km(center_lat, center_lng, lat, lng) > radius_km:
                                    skipped_radius += 1
                                    continue

                            opened_count += 1
                            driver.get(place_url)
                            interruptible_sleep(PAGE_LOAD_PAUSE)
                            name = _wait_for_place_name(driver, wait, previous_name)
                            if not name:
                                continue
                            previous_name = name

                            business = Business()
                            business.name = name
                            business.address = _text_from_selector(driver, ADDRESS_SELECTOR)

                            website_href = _href_from_selector(driver, WEBSITE_SELECTOR)
                            if website_href:
                                business.website = website_href
                                business.domain = (
                                    website_href.replace("https://", "")
                                    .replace("http://", "")
                                    .replace("www.", "")
                                    .split("/")[0]
                                )
                            else:
                                domain_text = _text_from_selector(driver, WEBSITE_SELECTOR)
                                if domain_text:
                                    business.domain = domain_text
                                    business.website = f"https://www.{domain_text}"

                            business.phone_number = _text_from_selector(driver, PHONE_SELECTOR)
                            if not (business.phone_number or "").strip():
                                skipped_no_phone += 1
                                continue

                            business.reviews_count, business.reviews_average = _parse_reviews(driver)
                            business.category = keyword.strip()
                            business.location = location
                            business.latitude, business.longitude = extract_coordinates_from_url(
                                driver.current_url
                            )
                            business.google_maps_url = driver.current_url.split("?")[0]

                            business_list.add_business(business)
                            qualified_count += 1
                            if lead_callback:
                                lead_callback(self._to_lead_result_single(business, location))

                        except JobCancelled:
                            raise
                        except StaleElementReferenceException:
                            continue
                        except Exception:
                            abort_if_cancelled()
                            continue

                        progress_callback(
                            _progress_pct(qualified_count, total, 2),
                            f"Extracting contact data ({qualified_count}/{total})",
                            qualified_count,
                        )

                    if qualified_count >= total:
                        break

                    _go_to_results(driver, search_results_url)
                    _scroll_feed(driver)

                found = qualified_count
                if found < total:
                    parts = [f"Found {found}/{total}"]
                    if radius_km and skipped_radius:
                        parts.append(f"{skipped_radius} outside {radius_km:g}km")
                    if skipped_no_phone:
                        parts.append(f"{skipped_no_phone} without phone")
                    if opened_count >= max_attempts:
                        parts.append(f"scanned {opened_count} listings")
                    progress_callback(90, " · ".join(parts), found)

                try:
                    driver.get(search_results_url)
                except Exception:
                    pass

                progress_callback(90, "Finalizing results", qualified_count)
                results = self._to_lead_result(business_list, location)
                progress_callback(100, "Completed", qualified_count)
                return results

        except JobCancelled:
            raise
        except (WebDriverException, RuntimeError) as exc:
            abort_if_cancelled()
            msg = str(exc).splitlines()[0] if str(exc) else type(exc).__name__
            msg = msg.encode("ascii", "replace").decode("ascii")
            raise RuntimeError(f"Google Maps scrape failed: {msg}") from exc

    def _to_lead_result_single(self, b, location: str) -> LeadResult:
        return LeadResult(
            name=b.name,
            address=b.address,
            phone_number=b.phone_number,
            website=b.website,
            domain=b.domain,
            category=b.category,
            location=location,
            reviews_count=b.reviews_count,
            reviews_average=b.reviews_average,
            latitude=b.latitude,
            longitude=b.longitude,
            source=self.DISPLAY_NAME,
            source_url=b.google_maps_url,
        )

    def _to_lead_result(self, business_list: BusinessList, location: str) -> list[LeadResult]:
        return [self._to_lead_result_single(b, location) for b in business_list]
