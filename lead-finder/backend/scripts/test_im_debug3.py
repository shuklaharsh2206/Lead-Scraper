import time

from selenium.webdriver.common.by import By

from scraper.browser import chrome_session
from scraper.plugins.indiamart.engine import (
    _dismiss_overlays,
    _listing_has_results,
    _phone_from_page,
    _scroll_listing,
    _search_via_homepage,
    _unique_proddetail_urls,
)

with chrome_session(visible_only=True) as driver:
    url = _search_via_homepage(driver, "interior designer", "Delhi")
    print("homepage result", url, flush=True)
    print("proddetail", len(_unique_proddetail_urls(driver)), flush=True)
    for u in _unique_proddetail_urls(driver)[:5]:
        print(" ", u[:100], flush=True)

    # try related search click
    driver.get("https://dir.indiamart.com/search.mp?ss=interior+designer+Delhi&prdsrc=1")
    time.sleep(6)
    rel = driver.find_elements(
        By.XPATH,
        "//*[contains(text(),'interior designer') and contains(text(),'Delhi')]",
    )
    print("related elems", len(rel), flush=True)
    for el in rel[:3]:
        print(" rel text:", (el.text or "")[:60], flush=True)
    if rel:
        driver.execute_script("arguments[0].click();", rel[0])
        time.sleep(8)
        _scroll_listing(driver)
        print("after related url", driver.current_url[:100], flush=True)
        print("proddetail after", len(_unique_proddetail_urls(driver)), flush=True)
        for u in _unique_proddetail_urls(driver)[:5]:
            print(" ", u[:100], flush=True)

    # manufacture Delhi - often used in tests
    from scraper.plugins.indiamart.engine import _search_via_direct_url
    u2 = _search_via_direct_url(driver, "manufacture", "Delhi")
    print("manufacture direct", u2, flush=True)
    print("manufacture proddetail", len(_unique_proddetail_urls(driver)), flush=True)
