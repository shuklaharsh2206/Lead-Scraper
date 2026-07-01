import sys
import re
import json
sys.path.insert(0, ".")

from selenium.webdriver.common.by import By
from scraper.browser import chrome_session
from services.progress_service import interruptible_sleep

url = "https://www.indiamart.com/proddetail/apartment-interior-designing-service-2851572769873.html"

with chrome_session(interactive=True) as driver:
    driver.get(url)
    interruptible_sleep(4)

    for el in driver.find_elements(By.XPATH, "//*[contains(text(),'Company Details')]"):
        try:
            if el.is_displayed():
                driver.execute_script("arguments[0].click();", el)
                interruptible_sleep(2)
                break
        except Exception:
            pass

    html = driver.page_source or ""
    body = driver.find_element(By.TAG_NAME, "body").text
    with open("scripts/im_ratings_body.txt", "w", encoding="utf-8") as f:
        f.write(body)

    for m in re.finditer(
        r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
        html,
        re.S | re.I,
    ):
        try:
            data = json.loads(m.group(1))
            items = data if isinstance(data, list) else [data]
            for item in items:
                if isinstance(item, dict) and item.get("aggregateRating"):
                    print("JSON-LD:", item["aggregateRating"])
        except Exception:
            pass

    patterns = [
        r"Ratings\s*&\s*Reviews[\s\S]{0,400}?(\d+\.?\d*)\s*(\d+)\s*Ratings",
        r"(\d+\.?\d*)\s*\n\s*(\d+)\s*Ratings",
        r"(\d+\.\d)\s+(\d+)\s*Ratings",
        r"(\d+\.\d)\s*\((\d+)\s*ratings?\)",
    ]
    for pat in patterns:
        m = re.search(pat, body, re.I)
        print(pat[:40], "->", m.groups() if m else None)
