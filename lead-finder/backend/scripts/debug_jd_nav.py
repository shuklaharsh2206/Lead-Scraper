"""Debug navigation result page."""
from scraper.browser import chrome_session
from scraper.plugins.justdial.engine import _navigate_to_listing

with chrome_session(interactive=True, visible_only=True) as driver:
    url = _navigate_to_listing(driver, "delhi", "manufacturer")
    print("url", url)
    print("html_len", len(driver.page_source))
    print("title", (driver.title or "")[:120])
    from selenium.webdriver.common.by import By

    links = driver.find_elements(By.XPATH, "//a[contains(@href,'_BZDET')]")
    print("bzdet", len(links))
    for i, el in enumerate(links[:8]):
        href = (el.get_attribute("href") or "")[:100]
        text = (el.text or "").replace("\n", " | ")[:80]
        print(i, href)
        print("  ", text)
