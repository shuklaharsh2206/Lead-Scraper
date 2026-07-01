from selenium.webdriver.common.by import By
from scraper.browser import chrome_session
from scraper.plugins.sulekha.engine import _resolve_listing_url, _phone_from_text
from services.progress_service import interruptible_sleep

def phones_on_page(driver):
    out = []
    for h3 in driver.find_elements(By.XPATH, "//h3"):
        name = (h3.text or "").strip()
        if not name or len(name) < 2:
            continue
        try:
            card = h3.find_element(
                By.XPATH,
                "./ancestor::article[1] | ./ancestor::div[contains(@class,'rounded')][1]",
            )
        except Exception:
            continue
        phone = _phone_from_text(card.text)
        if not phone:
            for tel in card.find_elements(By.XPATH, ".//a[starts-with(@href,'tel:')]"):
                phone = _phone_from_text((tel.get_attribute("href") or "").replace("tel:", ""))
                if phone:
                    break
        if phone:
            out.append((name[:35], phone))
    return out

with chrome_session(interactive=True) as driver:
    base = _resolve_listing_url(driver, "plumber", "Mumbai")
    all_leads = []
    seen = set()
    for page in range(1, 11):
        url = base if page == 1 else f"{base}/page-{page}"
        if page > 1:
            driver.get(url)
            interruptible_sleep(4)
        for _ in range(3):
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            interruptible_sleep(1)
        rows = phones_on_page(driver)
        for name, phone in rows:
            key = (name.lower(), phone)
            if key not in seen:
                seen.add(key)
                all_leads.append((name, phone))
        print(f"page {page}: +{len(rows)} visible, total unique {len(all_leads)}")
