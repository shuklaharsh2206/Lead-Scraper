import time

from selenium.webdriver.common.by import By

from scraper.browser import chrome_session

URLS = [
    "https://dir.indiamart.com/delhi/manufacturers.html",
    "https://dir.indiamart.com/delhi/manufacture.html",
    "https://dir.indiamart.com/impcat/manufacturers.html",
    "https://dir.indiamart.com/search.mp?ss=manufacturer+Delhi&prdsrc=1",
]

for url in URLS:
    with chrome_session(interactive=True, visible_only=True) as driver:
        driver.get(url)
        time.sleep(5)
        prod = len(driver.find_elements(By.XPATH, "//a[contains(@href,'proddetail')]"))
        print(url.split("/")[-1][:40], "-> proddetail", prod, "title", (driver.title or "")[:50])
        for el in driver.find_elements(By.XPATH, "//a[contains(@href,'proddetail')]")[:2]:
            print(" ", el.get_attribute("href")[:90])
