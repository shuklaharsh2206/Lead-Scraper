import sys
sys.path.insert(0, ".")

from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.by import By
from scraper.browser import chrome_session
from scraper.plugins.indiamart.engine import _scrape_proddetail
from services.progress_service import interruptible_sleep

keyword = "interior designer"
location = "delhi"

urls = [
    "https://dir.indiamart.com/search.mp?ss=interior+designer+delhi&prdsrc=1&v=4&mcat",
    "https://dir.indiamart.com/search.mp?ss=interior%20designer%20delhi&prdsrc=1",
]

with chrome_session(interactive=True) as driver:
    for url in urls:
        driver.get(url)
        interruptible_sleep(5)
        n = len(driver.find_elements(By.XPATH, "//a[contains(@href,'proddetail')]"))
        print(url[:70], "->", n, driver.title[:40])

    driver.get("https://www.indiamart.com/")
    interruptible_sleep(3)
    box = driver.find_element(By.CSS_SELECTOR, "#search_string")
    box.clear()
    box.send_keys(f"{keyword} {location}")
    box.send_keys(Keys.ENTER)
    interruptible_sleep(5)
    n = len(driver.find_elements(By.XPATH, "//a[contains(@href,'proddetail')]"))
    print("homepage search ->", n, driver.current_url)

