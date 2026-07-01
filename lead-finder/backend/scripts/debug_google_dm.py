import sys
sys.path.insert(0, ".")

import re
from selenium.webdriver.common.by import By
from scraper.browser import chrome_session
from pipeline.google_search import build_linkedin_query, _run_google_query, _dismiss_google_consent
from services.progress_service import interruptible_sleep

keyword = "interior Designe"
location = "Noida"
query = build_linkedin_query(keyword, location)

with chrome_session(interactive=True) as driver:
    ok = _run_google_query(driver, query)
    print("query ok:", ok)
    print("url:", driver.current_url)
    print("title:", driver.title)

    html = driver.page_source or ""
    print("html len:", len(html))
    print("captcha:", "unusual traffic" in html.lower() or "captcha" in html.lower())

    linkedin_urls = re.findall(r"linkedin\.com/in/[a-zA-Z0-9\-_%]+", html)
    print("linkedin urls in source:", len(set(linkedin_urls)))
    for u in list(dict.fromkeys(linkedin_urls))[:5]:
        print(" ", u)

    h3_count = len(driver.find_elements(By.CSS_SELECTOR, "h3"))
    print("h3 count:", h3_count)
    for h3 in driver.find_elements(By.CSS_SELECTOR, "h3")[:8]:
        print(" h3:", (h3.text or "")[:80])

    js_rows = driver.execute_script(
        """
        return Array.from(document.querySelectorAll('a[href*="linkedin.com/in/"]'))
          .map(a => {
            const h3 = a.querySelector('h3');
            return {title: h3 ? h3.innerText : null, href: a.href};
          });
        """
    )
    print("js anchor count:", len(js_rows or []))
    for row in (js_rows or [])[:5]:
        print(" ", row)
