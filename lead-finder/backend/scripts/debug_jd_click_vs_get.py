"""Compare driver.get vs click for JustDial profile pages."""
import re
import time

from selenium.webdriver.common.by import By

from scraper.browser import chrome_session
from scraper.plugins.justdial.engine import (
    _dismiss_popups,
    _navigate_via_homepage_search,
    _set_location_via_ui,
)


def html_info(driver, label: str) -> None:
    html = driver.page_source
    phones = re.findall(
        r"\+91[-\s]?[0-9]{10}|(?<!\d)(?:[6-9]\d{9})(?!\d)", html
    )
    print(label, "len", len(html), "title", (driver.title or "")[:80])
    print(" phones", phones[:5])


if __name__ == "__main__":
    with chrome_session(interactive=True, visible_only=True) as driver:
        _set_location_via_ui(driver, "delhi")
        listing = _navigate_via_homepage_search(driver, "delhi", "manufacturer")
        print("start", listing[:100])
        links = driver.find_elements(By.XPATH, "//a[contains(@href,'_BZDET')]")
        href = (links[3].get_attribute("href") or "").split("?")[0]
        print("target", href[:100])

        driver.get(href)
        time.sleep(5)
        _dismiss_popups(driver)
        html_info(driver, "after get")

        driver.back()
        time.sleep(3)
        html_info(driver, "after back")

        link = driver.find_elements(
            By.XPATH, f"//a[contains(@href,'{href.split('/')[-1][:20]}')]"
        )[0]
        driver.execute_script(
            "arguments[0].scrollIntoView({block:'center'});", link
        )
        time.sleep(0.5)
        driver.execute_script("arguments[0].click();", link)
        time.sleep(5)
        _dismiss_popups(driver)
        html_info(driver, "after click")
