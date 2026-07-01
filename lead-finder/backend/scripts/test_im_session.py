import time

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

from scraper.browser import chrome_session

with chrome_session(interactive=True, visible_only=True) as driver:
    driver.get("https://www.indiamart.com/")
    time.sleep(3)
    # set city Delhi if popup
    for xp in (
        "//span[contains(text(),'Delhi')]",
        "//a[contains(text(),'Delhi')]",
        "//*[contains(text(),'All India')]",
    ):
        for el in driver.find_elements(By.XPATH, xp):
            try:
                if el.is_displayed() and "Delhi" in (el.text or ""):
                    el.click()
                    time.sleep(1)
                    print("clicked city", el.text)
                    break
            except Exception:
                pass

    url = "https://dir.indiamart.com/search.mp?ss=interior+designer+delhi&prdsrc=1&v=4&mcatid=&catid="
    driver.get(url)
    time.sleep(8)
    for _ in range(5):
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(1.5)

    prod = driver.find_elements(By.XPATH, "//a[contains(@href,'proddetail')]")
    print("url", driver.current_url[:100])
    print("proddetail", len(prod))
    for el in prod[:5]:
        print(" ", el.get_attribute("href")[:100])

    # try clicking first related search
    rel = driver.find_elements(By.XPATH, "//*[text()='interior designer delhi' or text()='manufacture Delhi']")
    print("related", len(rel))
    if rel:
        driver.execute_script("arguments[0].click();", rel[0])
        time.sleep(6)
        prod2 = driver.find_elements(By.XPATH, "//a[contains(@href,'proddetail')]")
        print("after related click proddetail", len(prod2))
