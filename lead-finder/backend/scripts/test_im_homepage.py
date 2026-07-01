import time

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from scraper.browser import chrome_session

query = "manufacturer Delhi"

with chrome_session(interactive=True, visible_only=True) as driver:
    driver.get("https://www.indiamart.com/")
    time.sleep(4)
    for sel in ("#search_string", "input[name='ss']", "#search_box", "input[type='search']"):
        try:
            box = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, sel))
            )
            print("using", sel)
            box.click()
            box.clear()
            box.send_keys(query)
            time.sleep(2)
            # suggestions
            sugs = driver.find_elements(By.CSS_SELECTOR, "ul li, .as_D ui li, [class*='suggest'] li")
            print("suggestions", len(sugs))
            for s in sugs[:5]:
                print(" sug:", (s.text or "")[:80])
            box.send_keys(Keys.ENTER)
            time.sleep(8)
            print("url", driver.current_url[:120])
            prod = len(driver.find_elements(By.XPATH, "//a[contains(@href,'proddetail')]"))
            print("proddetail", prod)
            for el in driver.find_elements(By.XPATH, "//a[contains(@href,'proddetail')]")[:3]:
                print(" ", el.get_attribute("href")[:100])
            break
        except Exception as exc:
            print(sel, "failed", exc)
