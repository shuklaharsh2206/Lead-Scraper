import re
import time

from selenium.webdriver.common.by import By

from scraper.browser import chrome_session
from scraper.plugins.indiamart.engine import _build_search_url, _normalize_phone

with chrome_session(visible_only=True) as driver:
    driver.get(_build_search_url("manufacture", "Delhi"))
    time.sleep(8)
    for _ in range(4):
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(1.5)

    contacts = driver.find_elements(By.XPATH, "//*[normalize-space(text())='Contact Supplier']")
    print("cards", len(contacts), flush=True)

    for i, btn in enumerate(contacts[:3]):
        card = btn
        for _ in range(8):
            try:
                card = card.find_element(By.XPATH, "./..")
                txt = card.text or ""
                if "Contact Supplier" in txt and 20 < len(txt) < 500:
                    break
            except Exception:
                break
        lines = [ln.strip() for ln in (card.text or "").split("\n") if ln.strip()]
        print(f"\n--- card {i} ---", flush=True)
        print(lines, flush=True)

        before = set(re.findall(r"(?<!\d)(?:0)?[6-9]\d{9}(?!\d)", driver.page_source))
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", btn)
        time.sleep(0.5)
        driver.execute_script("arguments[0].click();", btn)
        time.sleep(4)

        tels = driver.find_elements(By.XPATH, "//a[starts-with(@href,'tel:')]")
        print("tel hrefs", [(t.get_attribute("href"), (t.text or "")[:20]) for t in tels], flush=True)
        after = set(re.findall(r"(?<!\d)(?:0)?[6-9]\d{9}(?!\d)", driver.page_source))
        print("new phones", sorted(after - before), flush=True)

        for xp in ("//button[contains(@class,'close')]", "//span[contains(@class,'close')]", "//*[text()='×']"):
            for el in driver.find_elements(By.XPATH, xp):
                try:
                    if el.is_displayed():
                        el.click()
                        time.sleep(0.5)
                except Exception:
                    pass

    # also check Call Now buttons
    calls = driver.find_elements(By.XPATH, "//*[contains(normalize-space(text()),'Call Now')]")
    print("\nCall Now buttons", len(calls), flush=True)
