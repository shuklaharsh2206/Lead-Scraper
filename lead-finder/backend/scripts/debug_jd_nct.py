"""Inspect nct category listing page structure."""
import re

from selenium.webdriver.common.by import By

from scraper.browser import chrome_session
from scraper.plugins.justdial.engine import _navigate_to_listing

with chrome_session(interactive=True, visible_only=True) as driver:
    _navigate_to_listing(driver, "delhi", "manufacturer")
    html = driver.page_source
    print("url", driver.current_url[:120])
    print("html_len", len(html))
    print("bzdet", len(driver.find_elements(By.XPATH, "//a[contains(@href,'_BZDET')]")))
    print("show number", len(driver.find_elements(
        By.XPATH, "//*[contains(translate(text(),'SHOW','show'),'show number')]"
    )))
    print("call class", len(driver.find_elements(By.CSS_SELECTOR, "[class*='call']")))
    print("listing cards", len(driver.find_elements(By.CSS_SELECTOR, "[class*='resultbox']")))
    print("store cards", len(driver.find_elements(By.CSS_SELECTOR, "[class*='store']")))
    # sample texts with phone pattern
    body = driver.find_element(By.TAG_NAME, "body").text
    phones = re.findall(r"(?<!\d)(?:[6-9]\d{9})(?!\d)", body)
    print("phones in body", phones[:10])
    lines = [ln.strip() for ln in body.split("\n") if ln.strip()]
    for ln in lines[:30]:
        print("L:", ln[:100])
