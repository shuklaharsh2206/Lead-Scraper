from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from scraper.browser import chrome_session
from services.progress_service import interruptible_sleep

def click_suggestion(driver, text):
    needle = text.strip().lower()
    for el in driver.find_elements(By.XPATH, "//li | //div[contains(@class,'suggest')]//li"):
        label = (el.text or "").strip()
        if label and needle in label.lower():
            driver.execute_script("arguments[0].click();", el)
            return True
    return False

with chrome_session(interactive=True) as driver:
    driver.get("https://www.sulekha.com")
    interruptible_sleep(3)
    city_inp = driver.find_element(By.XPATH, "//input[contains(@placeholder,'city')]")
    svc_inp = driver.find_element(By.XPATH, "//input[contains(@placeholder,'service')]")
    city_inp.click()
    city_inp.send_keys("Mumbai")
    interruptible_sleep(2)
    click_suggestion(driver, "Mumbai")
    interruptible_sleep(1.5)
    svc_inp.click()
    svc_inp.send_keys("plumber")
    interruptible_sleep(2)
    if not click_suggestion(driver, "plumber"):
        svc_inp.send_keys(Keys.ENTER)
    interruptible_sleep(6)
    print("url", driver.current_url)
    h3 = len(driver.find_elements(By.XPATH, "//h3"))
    prof = len(driver.find_elements(By.XPATH, "//a[contains(@href,'/profile/')]"))
    print("h3", h3, "profiles", prof)
