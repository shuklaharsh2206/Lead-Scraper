import sys
sys.path.insert(0, ".")

from selenium.webdriver.common.by import By
from scraper.browser import chrome_session
from services.progress_service import interruptible_sleep

url = "https://www.indiamart.com/proddetail/interior-designing-21227741048.html"

with chrome_session(interactive=True) as driver:
    driver.get(url)
    interruptible_sleep(4)
    body = driver.find_element(By.TAG_NAME, "body").text
    lines = [l.strip() for l in body.split("\n") if l.strip()][:35]
    with open("scripts/im_page_body.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
        f.write("\n\n--- links ---\n")
        for a in driver.find_elements(By.XPATH, "//a[@href]"):
            t = (a.text or "").strip().replace("\n", " ")
            h = a.get_attribute("href") or ""
            if t and len(t) < 80 and "indiamart" not in t.lower():
                f.write(f"{t!r} -> {h[:90]}\n")
