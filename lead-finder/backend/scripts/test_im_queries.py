import time

from selenium.webdriver.common.by import By

from scraper.browser import chrome_session

for q in ("interior+designer+delhi", "manufacture+Delhi", "manufacturer+Delhi"):
    URL = f"https://dir.indiamart.com/search.mp?ss={q}&prdsrc=1"
    with chrome_session(interactive=True, visible_only=True) as driver:
        driver.get(URL)
        time.sleep(6)
        prod = len(driver.find_elements(By.XPATH, "//a[contains(@href,'proddetail')]"))
        cmpy = len(driver.find_elements(By.XPATH, "//a[contains(@href,'indiamart.com/') and not(contains(@href,'proddetail')) and not(contains(@href,'dir.'))]"))
        print(q, "proddetail", prod, "company-ish", cmpy)
        for el in driver.find_elements(By.XPATH, "//a[contains(@href,'proddetail')]")[:3]:
            print(" ", el.get_attribute("href")[:100])
