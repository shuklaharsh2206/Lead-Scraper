import sys
sys.path.insert(0, ".")

from selenium.webdriver.common.by import By
from scraper.browser import chrome_session
from pipeline.google_search import build_linkedin_query, _run_google_query, _normalize_linkedin_url

keyword = "interior Designe"
location = "Noida"
query = build_linkedin_query(keyword, location)

with chrome_session(interactive=True) as driver:
    _run_google_query(driver, query)
    seen = set()
    for h3 in driver.find_elements(By.CSS_SELECTOR, "h3"):
        title = (h3.text or "").strip()
        if not title:
            continue
        try:
            a = h3.find_element(By.XPATH, "./ancestor::a[1]")
            href = a.get_attribute("href") or ""
        except Exception:
            continue
        if "linkedin.com/in/" not in href:
            continue
        norm = _normalize_linkedin_url(href)
        if norm and norm not in seen:
            seen.add(norm)
            print(title, "->", norm)
