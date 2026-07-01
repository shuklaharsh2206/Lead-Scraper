from selenium.webdriver.common.by import By

from scraper.browser import chrome_session
from scraper.plugins.indiamart.engine import (
    _collect_proddetail_urls,
    _search_via_direct_url,
    _search_via_homepage,
)

with chrome_session(interactive=True) as driver:
    u1 = _search_via_direct_url(driver, "manufacture", "Delhi")
    print("direct", u1)
    if u1:
        n = len(driver.find_elements(By.XPATH, "//a[contains(@href,'proddetail')]"))
        print("proddetail links on direct", n)
        urls = _collect_proddetail_urls(driver, u1, 5)
        print("collected", len(urls))

    u2 = _search_via_homepage(driver, "manufacture", "Delhi")
    print("homepage", u2)
    if u2:
        n2 = len(driver.find_elements(By.XPATH, "//a[contains(@href,'proddetail')]"))
        print("proddetail links on homepage result", n2)
