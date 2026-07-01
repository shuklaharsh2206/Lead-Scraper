import time

from selenium.webdriver.common.by import By

from scraper.browser import chrome_session

URLS = [
    "https://dir.indiamart.com/search.mp?ss=manufacture&cq=Delhi&prdsrc=1",
    "https://dir.indiamart.com/search.mp?ss=manufacturer&cq=Delhi&prdsrc=1",
    "https://dir.indiamart.com/search.mp?ss=manufacture+Delhi&prdsrc=1",
    "https://dir.indiamart.com/search.mp?ss=interior+designer&cq=delhi&prdsrc=1",
]

for url in URLS:
    with chrome_session(interactive=True, visible_only=True) as driver:
        driver.get(url)
        time.sleep(6)
        for _ in range(3):
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(1)
        prod = len(driver.find_elements(By.XPATH, "//a[contains(@href,'proddetail')]"))
        contact = len(driver.find_elements(By.XPATH, "//*[contains(text(),'Contact Supplier')]"))
        body = driver.find_element(By.TAG_NAME, "body").text
        lines = [ln for ln in body.splitlines() if ln.strip()][:8]
        print(url.split("ss=")[1][:50])
        print("  proddetail", prod, "contact", contact)
        print("  lines", lines)
