import time

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from scraper.browser import chrome_session

with chrome_session(interactive=True, visible_only=True) as driver:
    driver.get("https://www.indiamart.com/")
    time.sleep(3)
    box = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, "#search_string"))
    )
    box.click()
    box.clear()
    box.send_keys("manufacturer")
    time.sleep(2)
    sugs = driver.find_elements(
        By.XPATH,
        "//ul[contains(@class,'ui-autocomplete')]/li | "
        "//div[contains(@class,'as_D')]//li | "
        "//ul[@id='search_list']/li",
    )
    if not sugs:
        sugs = driver.find_elements(By.CSS_SELECTOR, "ul li")
    print("suggestions with manufacturer:")
    for s in sugs:
        t = (s.text or "").strip()
        if t and ("manufact" in t.lower() or "delhi" in t.lower()):
            print(" -", t[:100])
    # click first manufacturer-related suggestion in delhi
    clicked = False
    for s in sugs:
        t = (s.text or "").lower()
        if "manufact" in t and "delhi" in t:
            s.click()
            clicked = True
            print("clicked", s.text[:80])
            break
    if not clicked:
        box.send_keys(Keys.ENTER)
        print("pressed enter")
    time.sleep(8)
    print("url", driver.current_url[:120])
    prod = driver.find_elements(By.XPATH, "//a[contains(@href,'proddetail')]")
    print("proddetail", len(prod))
    for el in prod[:5]:
        print(" ", el.get_attribute("href")[:100])
