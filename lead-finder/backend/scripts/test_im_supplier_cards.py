import re
import time

from selenium.webdriver.common.by import By

from scraper.browser import chrome_session
from scraper.plugins.indiamart.engine import _phone_from_page, _normalize_phone

url = "https://dir.indiamart.com/search.mp?ss=interior+designer+delhi&prdsrc=1&v=4&mcatid=&catid="

with chrome_session(interactive=True, visible_only=True) as driver:
    driver.get(url)
    time.sleep(6)
    contacts = driver.find_elements(
        By.XPATH, "//*[normalize-space(text())='Contact Supplier']"
    )
    print("contacts", len(contacts))
    for i, btn in enumerate(contacts[:3]):
        card = btn
        for _ in range(6):
            try:
                card = card.find_element(By.XPATH, "./..")
                txt = card.text or ""
                if "Contact Supplier" in txt and len(txt) < 400:
                    break
            except Exception:
                break
        lines = [ln.strip() for ln in (card.text or "").split("\n") if ln.strip()]
        print(f"\n--- card {i} ---")
        print(lines)
        before = set(re.findall(r"(?<!\d)(?:[6-9]\d{9})(?!\d)", driver.page_source))
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", btn)
        time.sleep(0.5)
        driver.execute_script("arguments[0].click();", btn)
        time.sleep(3)
        after_html = driver.page_source
        after = set(re.findall(r"(?<!\d)(?:[6-9]\d{9})(?!\d)", after_html))
        print("new phones", sorted(after - before))
        print("tel links", [
            (t.get_attribute("href") or "")[:30]
            for t in driver.find_elements(By.XPATH, "//a[starts-with(@href,'tel:')]")
        ])
        phone = _phone_from_page(driver)
        print("phone_from_page", phone)
        # close modal
        for xp in ("//button[contains(@class,'close')]", "//span[contains(@class,'close')]"):
            for el in driver.find_elements(By.XPATH, xp):
                try:
                    if el.is_displayed():
                        el.click()
                        time.sleep(0.5)
                except Exception:
                    pass
