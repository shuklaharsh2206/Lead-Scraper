"""Run zip scraper chrome setup against one profile URL."""
import json
import re
import time

from selenium import webdriver
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

URL = (
    "https://www.justdial.com/Delhi/Amazing-Solutions-Rohini/"
    "011PXX11-XX11-240620023413-P5G9_BZDET"
)


def create_driver():
    opts = webdriver.ChromeOptions()
    opts.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/121.0.0.0 Safari/537.36"
    )
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-gpu")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--window-size=1200,900")
    opts.add_argument("--start-maximized")
    opts.add_argument("--disable-blink-features=AutomationControlled")
    opts.add_experimental_option("excludeSwitches", ["enable-automation"])
    opts.add_experimental_option("useAutomationExtension", False)
    drv = webdriver.Chrome(service=ChromeService(), options=opts)
    try:
        drv.execute_cdp_cmd(
            "Page.addScriptToEvaluateOnNewDocument",
            {
                "source": (
                    "Object.defineProperty(navigator, 'webdriver', "
                    "{get: () => undefined})"
                )
            },
        )
    except Exception:
        pass
    return drv


if __name__ == "__main__":
    driver = create_driver()
    try:
        driver.get("https://www.justdial.com")
        time.sleep(2)
        driver.get(URL)
        try:
            WebDriverWait(driver, 15).until(
                EC.any_of(
                    EC.presence_of_element_located(
                        (By.CSS_SELECTOR, 'script[type="application/ld+json"]')
                    ),
                    EC.presence_of_element_located((By.TAG_NAME, "h1")),
                )
            )
        except Exception as exc:
            print("wait failed", exc)
        time.sleep(2)
        html = driver.page_source
        print("html_len", len(html))
        print("title", (driver.title or "")[:100])
        m = re.search(
            r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
            html,
            re.S | re.I,
        )
        if m:
            try:
                j = json.loads(m.group(1))
                print("jsonld name", (j if isinstance(j, dict) else j[0]).get("name"))
                print("jsonld phone", (j if isinstance(j, dict) else j[0]).get("telephone"))
            except Exception as exc:
                print("jsonld parse err", exc)
        phones = re.findall(
            r"\+91[-\s]?[0-9]{10}|(?<!\d)(?:[6-9]\d{9})(?!\d)", html
        )
        print("phones", phones[:5])
    finally:
        driver.quit()
