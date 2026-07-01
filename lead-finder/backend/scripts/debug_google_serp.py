"""Inspect Google SERP h3 titles for LinkedIn results."""
import re
import sys
sys.path.insert(0, ".")

from selenium.webdriver.common.by import By
from scraper.browser import chrome_session
from pipeline.google_search import build_linkedin_query, _dismiss_google_consent, _normalize_linkedin_url
from services.progress_service import interruptible_sleep
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

keyword = "interior designer"
location = "Noida"
query = build_linkedin_query(keyword, location)

with chrome_session(interactive=True) as driver:
    driver.get("https://www.google.com/ncr")
    interruptible_sleep(2)
    _dismiss_google_consent(driver)
    box = WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.NAME, "q")))
    box.clear()
    box.send_keys(query)
    box.send_keys(Keys.ENTER)
    interruptible_sleep(3)

    seen = set()
    for h3 in driver.find_elements(By.CSS_SELECTOR, "h3"):
        title = (h3.text or "").strip()
        if not title or "linkedin" in title.lower():
            continue
        try:
            a = h3.find_element(By.XPATH, "./ancestor::a[1]")
            href = a.get_attribute("href") or ""
        except Exception:
            continue
        if "linkedin.com/in/" not in href:
            continue
        norm = _normalize_linkedin_url(href)
        if not norm or norm in seen:
            continue
        seen.add(norm)
        # snippet: sibling text after h3's container
        try:
            block = h3.find_element(By.XPATH, "./ancestor::div[3]")
            snippet = (block.text or "").replace(title, "").strip()[:200]
        except Exception:
            snippet = ""
        print(f"URL: {norm}")
        print(f"Title: {title}")
        print(f"Snippet: {snippet}")
        print()
        if len(seen) >= 8:
            break
