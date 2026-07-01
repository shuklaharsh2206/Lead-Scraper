import time

from selenium.webdriver.common.by import By

from scraper.browser import chrome_session

URL = "https://dir.indiamart.com/search.mp?ss=interior+designer+delhi&prdsrc=1"

with chrome_session(interactive=True, visible_only=True) as driver:
    driver.get(URL)
    time.sleep(6)
    seen = set()
    for el in driver.find_elements(By.XPATH, "//a[contains(@href,'indiamart.com/')]"):
        href = (el.get_attribute("href") or "").split("?")[0]
        text = (el.text or "").strip().replace("\n", " ")
        if not href or href in seen:
            continue
        if any(x in href for x in ("dir.", "help.", "seller.", "my.", "export.", "corporate.", "play.google", "linkedin")):
            continue
        if "www.indiamart.com/" not in href:
            continue
        path = href.replace("https://www.indiamart.com/", "").replace("http://www.indiamart.com/", "")
        if not path or path.startswith("proddetail") or path in ("", "privacy-policy.html", "terms-of-use.html", "search.html"):
            continue
        seen.add(href)
        print(text[:60], "->", href[:100])
