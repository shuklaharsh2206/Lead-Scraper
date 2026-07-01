import re
import time

from scraper.browser import chrome_session

url = "https://dir.indiamart.com/search.mp?ss=interior+designer+delhi&prdsrc=1&v=4&mcatid=&catid="

with chrome_session(interactive=True, visible_only=True) as driver:
    driver.get("https://www.indiamart.com/")
    time.sleep(2)
    driver.get(url)
    time.sleep(10)
    html = driver.page_source
    print("len", len(html))
    for pat in ("proddetail", "displayid", "mcatid", "product", "supplier", "CONTACT"):
        print(pat, html.lower().count(pat.lower()))
    ids = re.findall(r"displayid[\"']?\s*[:=]\s*[\"']?(\d+)", html, re.I)
    print("displayids", ids[:10])
    urls = re.findall(r"https://www\.indiamart\.com/[a-z0-9-]+/", html)
    uniq = sorted(set(urls))[:15]
    for u in uniq:
        print("url", u)
