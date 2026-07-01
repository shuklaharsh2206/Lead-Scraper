"""Try homepage search variants."""
import time

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from scraper.browser import chrome_session
from scraper.plugins.justdial.engine import (
    _click_best_suggestion,
    _click_category_suggestion,
    _dismiss_popups,
    _set_location_via_ui,
)


def try_search(mode: str) -> None:
    with chrome_session(interactive=True, visible_only=True) as driver:
        _set_location_via_ui(driver, "delhi")
        driver.get("https://www.justdial.com")
        time.sleep(2)
        _dismiss_popups(driver)
        loc = WebDriverWait(driver, 8).until(
            EC.presence_of_element_located((By.ID, "srch_loc"))
        )
        loc.click()
        loc.clear()
        loc.send_keys("delhi")
        time.sleep(1)
        _click_best_suggestion(driver, "delhi")
        time.sleep(1)
        search = WebDriverWait(driver, 8).until(
            EC.presence_of_element_located((By.ID, "main-auto"))
        )
        search.click()
        search.clear()
        search.send_keys("manufacturer")
        time.sleep(1.5)
        _dismiss_popups(driver)
        if mode == "category":
            _click_category_suggestion(driver, "manufacturer", "delhi")
        elif mode == "best":
            _click_best_suggestion(driver, "manufacturer")
        else:
            search.send_keys(Keys.ENTER)
        time.sleep(6)
        links = driver.find_elements(By.XPATH, "//a[contains(@href,'_BZDET')]")
        print(mode, "url", driver.current_url[:100])
        print(mode, "title", (driver.title or "")[:90])
        print(mode, "bzdet", len(links))
        suggestions = driver.find_elements(
            By.XPATH, "//ul[@id='main-auto-suggest']/li"
        )
        if suggestions and mode == "list":
            print("suggestions:")
            for s in suggestions[:6]:
                print(" -", (s.text or "").replace("\n", " | ")[:100])


if __name__ == "__main__":
    for m in ("list", "enter", "best", "category"):
        try_search(m)
