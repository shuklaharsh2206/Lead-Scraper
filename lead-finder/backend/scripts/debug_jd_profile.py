"""One-off debug: JustDial profile extraction."""
import re
import time

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from scraper.browser import chrome_session
from scraper.plugins.justdial.engine import (
    _dismiss_popups,
    _scrape_current_profile_page,
    _set_location_via_ui,
)

URL = (
    "https://www.justdial.com/Delhi/Amazing-Solutions-Rohini/"
    "011PXX11-XX11-240620023413-P5G9_BZDET"
)

if __name__ == "__main__":
    with chrome_session(interactive=True, visible_only=True) as driver:
        _set_location_via_ui(driver, "delhi")
        driver.get(URL)
        try:
            WebDriverWait(driver, 20).until(
                EC.presence_of_element_located((By.ID, "__next"))
            )
        except Exception as exc:
            print("wait __next failed", exc)
        time.sleep(3)
        _dismiss_popups(driver)
        html = driver.page_source
        print("html_len", len(html))
        print("html_snip", repr(html[:300]))
        print("title", (driver.title or "")[:120])
        phones = re.findall(
            r"\+91[-\s]?[0-9]{10}|(?<!\d)(?:[6-9]\d{9})(?!\d)", html
        )
        print("phones in html", phones[:5])
        data = _scrape_current_profile_page(driver, URL)
        print("scraped", data)
