import time

from selenium.webdriver.common.by import By

from scraper.browser import chrome_session
from scraper.plugins.indiamart.engine import _scroll_listing, _unique_proddetail_urls

urls = [
    "https://dir.indiamart.com/impcat/interior-design.html",
    "https://dir.indiamart.com/delhi/interior-designers.html",
    "https://dir.indiamart.com/delhi/manufacturers.html",
    "https://dir.indiamart.com/search.mp?ss=interior+designer+delhi&prdsrc=1&v=4&mcatid=&catid=",
    "https://www.indiamart.com/proddetail/interior-designing-21227741048.html",
]

for url in urls:
    with chrome_session(visible_only=True) as driver:
        driver.get(url)
        time.sleep(8)
        _scroll_listing(driver)
        prods = _unique_proddetail_urls(driver)
        contacts = driver.find_elements(By.XPATH, "//*[normalize-space(text())='Contact Supplier']")
        title = (driver.title or "")[:80]
        print(f"\n{url.split('indiamart.com/')[-1][:60]}", flush=True)
        print(f"  title: {title}", flush=True)
        print(f"  proddetail: {len(prods)} contact: {len(contacts)}", flush=True)
        for u in prods[:3]:
            print(f"   {u[:90]}", flush=True)
