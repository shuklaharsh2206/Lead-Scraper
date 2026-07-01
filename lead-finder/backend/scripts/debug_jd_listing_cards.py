"""Debug listing-page card extraction for JustDial."""
import re
import time

from selenium.webdriver.common.by import By

from scraper.browser import chrome_session
from scraper.plugins.justdial.engine import (
    _dismiss_popups,
    _navigate_via_homepage_search,
    _set_location_via_ui,
)


def _phones(text: str) -> list[str]:
    return re.findall(
        r"\+91[-\s]?[0-9]{10}|(?<!\d)(?:[6-9]\d{9})(?!\d)", text or ""
    )


if __name__ == "__main__":
    with chrome_session(interactive=True, visible_only=True) as driver:
        _set_location_via_ui(driver, "delhi")
        url = _navigate_via_homepage_search(driver, "delhi", "manufacturer")
        print("listing_url", url)
        print("html_len", len(driver.page_source))
        links = driver.find_elements(By.XPATH, "//a[contains(@href,'_BZDET')]")
        print("bzdet links", len(links))
        for i, link in enumerate(links[:5]):
            href = (link.get_attribute("href") or "").split("?")[0]
            text = (link.text or "").strip().replace("\n", " | ")
            print(f"\n--- card {i+1} ---")
            print("href", href[:90])
            print("link text", text[:120])
            # parent card container
            card = link
            for _ in range(5):
                try:
                    card = card.find_element(By.XPATH, "./..")
                    blob = card.text or ""
                    if len(blob) > 40:
                        print("card text", blob[:250].replace("\n", " | "))
                        print("card phones", _phones(blob)[:3])
                        show = card.find_elements(
                            By.XPATH,
                            ".//*[contains(text(),'Show Number') or "
                            "contains(text(),'show number') or "
                            "contains(text(),'Show No')]",
                        )
                        print("show number btns", len(show))
                        if show:
                            try:
                                driver.execute_script(
                                    "arguments[0].scrollIntoView({block:'center'});",
                                    show[0],
                                )
                                time.sleep(0.5)
                                driver.execute_script(
                                    "arguments[0].click();", show[0]
                                )
                                time.sleep(2)
                                blob2 = card.text or ""
                                html2 = driver.page_source
                                print("after click card phones", _phones(blob2)[:3])
                                print("after click page phones", _phones(html2)[:5])
                                tels = driver.find_elements(
                                    By.CSS_SELECTOR, "a[href^='tel:']"
                                )
                                print("tel links", len(tels))
                                for t in tels[:3]:
                                    print(" tel", t.get_attribute("href"))
                            except Exception as exc:
                                print("click err", exc)
                        break
                except Exception:
                    break
