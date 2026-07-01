import time

from selenium.webdriver.common.by import By

from scraper.browser import chrome_session

URL = "https://dir.indiamart.com/search.mp?ss=manufacture+Delhi&prdsrc=1"

with chrome_session(interactive=True, visible_only=True) as driver:
    driver.get(URL)
    time.sleep(6)
    html_len = len(driver.page_source)
    title = driver.title
    print("html_len", html_len)
    print("title", title[:100] if title else "")
    print("url", driver.current_url[:120])
    for xp in (
        "//a[contains(@href,'proddetail')]",
        "//a[contains(@href,'/company/')]",
        "//div[contains(@class,'product')]",
        "//div[contains(@class,'card')]",
    ):
        els = driver.find_elements(By.XPATH, xp)
        print(xp, len(els))
        for el in els[:2]:
            print(" ", (el.get_attribute("href") or el.text or "")[:90])
    body = driver.find_element(By.TAG_NAME, "body").text
    print("body lines", len(body.splitlines()))
    for ln in body.splitlines()[:25]:
        if ln.strip():
            print("L:", ln.strip()[:100])
