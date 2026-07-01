import time

from selenium.webdriver.common.by import By

from scraper.browser import chrome_session

URL = "https://dir.indiamart.com/search.mp?ss=interior+designer+delhi&prdsrc=1"

with chrome_session(interactive=True, visible_only=True) as driver:
    driver.get(URL)
    time.sleep(4)
    for i in range(6):
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(1.5)
    prod = driver.find_elements(By.XPATH, "//a[contains(@href,'proddetail')]")
    print("proddetail after scroll", len(prod))
    for el in prod[:5]:
        print(" ", el.get_attribute("href")[:110])

    contact = driver.find_elements(By.XPATH, "//*[contains(text(),'Contact Supplier')]")
    print("contact supplier", len(contact))
    for el in contact[:3]:
        parent = el
        for _ in range(4):
            try:
                parent = parent.find_element(By.XPATH, "./..")
            except Exception:
                break
        print("card:", (parent.text or "").replace("\n", " | ")[:150])

    # click first contact supplier
    if contact:
        driver.execute_script("arguments[0].click();", contact[0])
        time.sleep(4)
        print("after click url", driver.current_url[:120])
        print("tel", len(driver.find_elements(By.XPATH, "//a[starts-with(@href,'tel:')]")))
