import sys

from selenium.webdriver.common.by import By

from scraper.browser import chrome_session
from scraper.plugins.indiamart.engine import (
    _build_search_url,
    _dismiss_overlays,
    _phone_from_page,
    _reveal_phone,
    _resolve_listing_url,
    _scrape_proddetail,
    _scroll_listing,
    _select_location_city,
    _unique_proddetail_urls,
    _wait_for_search_results,
)

keyword, location = "interior designer", "Delhi"

with chrome_session(visible_only=True) as driver:
    driver.get("https://www.indiamart.com/")
    import time
    time.sleep(2)
    _dismiss_overlays(driver)
    _select_location_city(driver, location)

    url = _build_search_url(keyword, location)
    print("search url", url, flush=True)
    driver.get(url)
    time.sleep(5)
    _dismiss_overlays(driver)
    _scroll_listing(driver)
    ok = _wait_for_search_results(driver, timeout=20)
    print("wait ok", ok, flush=True)
    print("current", driver.current_url[:100], flush=True)
    prods = _unique_proddetail_urls(driver)
    print("proddetail urls", len(prods), flush=True)
    for u in prods[:5]:
        print(" ", u[:100], flush=True)

    if not prods:
        fallback = _resolve_listing_url(driver, keyword, location)
        print("fallback url", fallback, flush=True)
        prods = _unique_proddetail_urls(driver)
        print("after fallback proddetail", len(prods), flush=True)

    if prods:
        listing = _scrape_proddetail(driver, prods[0], keyword, location)
        print("listing", listing, flush=True)
        if listing:
            print("phone", listing.phone, "company", listing.company_name, flush=True)
