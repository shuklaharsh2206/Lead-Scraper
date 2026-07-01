import re
import time

from selenium.webdriver.common.by import By

from scraper.browser import chrome_session
from scraper.plugins.indiamart.engine import (
    _build_search_url,
    _dismiss_overlays,
    _phone_from_page,
    _scroll_listing,
    _select_location_city,
)

keyword, location = "interior designer", "Delhi"

with chrome_session(visible_only=True) as driver:
    driver.get("https://www.indiamart.com/")
    time.sleep(2)
    _dismiss_overlays(driver)
    _select_location_city(driver, location)
    driver.get(_build_search_url(keyword, location))
    time.sleep(8)
    _scroll_listing(driver)
    for _ in range(5):
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(1.5)

    html = driver.page_source
    print("html len", len(html), flush=True)
    print("proddetail in html", html.lower().count("proddetail"), flush=True)
    print("displayid matches", re.findall(r"displayid[\"']?\s*[:=]\s*[\"']?(\d+)", html, re.I)[:5], flush=True)

    contacts = driver.find_elements(By.XPATH, "//*[normalize-space(text())='Contact Supplier']")
    print("contact supplier buttons", len(contacts), flush=True)

    seen = set()
    for el in driver.find_elements(By.XPATH, "//a[contains(@href,'indiamart.com/')]"):
        href = (el.get_attribute("href") or "").split("?")[0]
        text = (el.text or "").strip().replace("\n", " ")[:50]
        if href in seen:
            continue
        if any(x in href for x in ("dir.", "help.", "seller.", "my.", "export.")):
            continue
        seen.add(href)
        if "www.indiamart.com" in href or "proddetail" in href:
            print(text, "->", href[:110], flush=True)

    if contacts:
        btn = contacts[0]
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", btn)
        time.sleep(0.5)
        driver.execute_script("arguments[0].click();", btn)
        time.sleep(4)
        print("after click url", driver.current_url[:120], flush=True)
        print("tel links", len(driver.find_elements(By.XPATH, "//a[starts-with(@href,'tel:')]")), flush=True)
        print("phone", _phone_from_page(driver), flush=True)
        body = driver.find_element(By.TAG_NAME, "body").text
        print("body head", "\n".join(body.splitlines()[:25]), flush=True)
