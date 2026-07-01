import sys
sys.path.insert(0, ".")

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from scraper.browser import chrome_session
from services.progress_service import interruptible_sleep

with chrome_session(interactive=True) as driver:
    tests = [
        "https://www.indiamart.com/",
        "https://dir.indiamart.com/impcat/interior-designers.html",
        "https://dir.indiamart.com/impcat/interior-designer.html",
        "https://dir.indiamart.com/delhi/",
    ]
    for url in tests:
        driver.get(url)
        interruptible_sleep(4)
        html_len = len(driver.page_source or "")
        title = driver.title
        pd = len(driver.find_elements(By.XPATH, "//a[contains(@href,'proddetail')]"))
        co = len(driver.find_elements(By.XPATH, "//a[contains(@href,'/company/')]"))
        print(f"{url}\n  title={title[:50]} len={html_len} proddetail={pd} company={co}")

    # homepage search
    driver.get("https://www.indiamart.com/")
    interruptible_sleep(3)
    for sel in ["#search_string", "input[name='ss']", "input[type='search']", "#search_box"]:
        try:
            box = driver.find_element(By.CSS_SELECTOR, sel)
            print("search box found:", sel)
            box.clear()
            box.send_keys("interior designer delhi")
            box.send_keys(Keys.ENTER)
            interruptible_sleep(5)
            print("after search:", driver.current_url[:80])
            print("title:", driver.title[:60])
            print("proddetail:", len(driver.find_elements(By.XPATH, "//a[contains(@href,'proddetail')]")))
            print("company:", len(driver.find_elements(By.XPATH, "//a[contains(@href,'/company/')]")))
            break
        except Exception:
            pass
