import re
import time

from selenium.webdriver.common.by import By

from scraper.browser import chrome_session

URL = "https://dir.indiamart.com/search.mp?ss=manufacture+Delhi&prdsrc=1"

with chrome_session(interactive=True, visible_only=True) as driver:
    driver.get(URL)
    time.sleep(6)
    html = driver.page_source
    patterns = set(re.findall(r'https?://[^"\'\s>]+indiamart[^"\'\s>]+', html))
    for p in sorted(patterns)[:40]:
        if "proddetail" in p or "company" in p or "/delhi" in p.lower():
            print(p[:120])
    print("--- all unique path types ---")
    paths = set()
    for m in re.findall(r'href="(https?://[^"]+)"', html):
        if "indiamart" in m:
            paths.add(m.split("?")[0])
    for p in sorted(paths)[:30]:
        print(p)
